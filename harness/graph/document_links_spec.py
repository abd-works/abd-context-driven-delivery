"""A markdown link from one file the graph reads to another, held on the graph as a links edge from the first file's File
node to the second's, so a view asks the graph which documents a document points to, and which point to it, without
reading every file again. A refresh keeps the edges as a fresh read draws them: a file read again links again, a file
kept whose target was read again links to the target's new File node, and a file kept that names a file just added
links to it."""

import shutil
import sys
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.document_links import DocumentLinks
from harness.graph.graph import Graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_BOARD = "board/.context/story-map.md"
_SHELF = "shelf/.context/story-map.md"
_TILL = "till/.context/story-map.md"
_MODEL = "board/.context/board-model.md"
# Seed: the board's map links to the shelf's map at one of its epics, to a page outside the project, to a place in
# itself, and to a file no practice reads; the shelf's map links back to the board's.
_BOARD_MAP = (
    "# Story Map — Board\n\n"
    "Stock comes from the [shelf map](../../shelf/.context/story-map.md#e-stock-shelf); see also [the guide](https://example.com/guide),"
    " [the board epic](#e-move-work-on-board) and [the notes](notes.txt).\n\n"
    "# (E) Move Work On Board\n\n## (E) Display Board\n\n### (S) Person --> Open Board\n"
)
_SHELF_MAP = "# Story Map — Shelf\n\nBack to the [board](../../board/.context/story-map.md).\n\n# (E) Stock Shelf\n\n## (E) Fill Shelf\n\n### (S) Person --> Fill Shelf\n"
_TILL_MAP = "# Story Map — Till\n\n# (E) Take Payment\n\n## (E) Charge Card\n\n### (S) Person --> Charge Card\n"
# Seed: a Clean Engineering model of the board, which another practice reads, linking to the board's map and to the
# till's map before the till has one.
_BOARD_MODEL = (
    "# board\n\nStories: [board map](story-map.md); payment: [till map](../../till/.context/story-map.md).\n\n"
    "## **Board** <<Entity>>\n\nThe board shows columns.\n\n+ Board()\n------\n"
)


def _links(graph: Graph) -> list:
    """Each links edge the graph holds, by the practice and file of each end."""
    return sorted(
        (edge.parent.practice.key, edge.parent.source.file, edge.child.practice.key, edge.child.source.file)
        for practice in graph.practices.opened.values()
        for edge in practice.reading.in_graph.edge_index.of("links")
    )


def _read(root: Path) -> Graph:
    """The graph a fresh read of every file of root the practices read holds."""
    graph = Graph()
    files = [name for name in (_BOARD, _SHELF, _TILL, _MODEL) if (root / name).is_file()]
    graph.load_files(str(root), ["stories", "clean_engineering"], files)
    return graph


class _ResolvesOf:
    """How many times the links of a refresh (*DocumentLinks*) resolve the path of one file, while they are counted."""

    def __init__(self, path: Path) -> None:
        self.resolved = 0
        self._path = path.resolve()
        self._kept = Path.resolve

    def __enter__(self) -> "_ResolvesOf":
        counted, kept = self, self._kept

        def counting(path, *arguments, **named):
            found = kept(path, *arguments, **named)
            if found == counted._path and sys._getframe(1).f_code.co_filename.endswith("document_links.py"):
                counted.resolved += 1
            return found

        Path.resolve = counting
        return self

    def __exit__(self, *_failure) -> None:
        Path.resolve = self._kept


class _LinksFollowed:
    """The links a refresh follows (*DocumentLinks*), by the file that writes each and the file it names, while they are
    counted."""

    def __init__(self) -> None:
        self.links: list[tuple[str, str]] = []
        self._kept = DocumentLinks._reached

    def __enter__(self) -> "_LinksFollowed":
        followed, kept = self, self._kept

        def counting(links, node, link, beyond):
            followed.links.append((node.source.file, link.file))
            return kept(links, node, link, beyond)

        DocumentLinks._reached = counting
        return self

    def __exit__(self, *_failure) -> None:
        DocumentLinks._reached = self._kept
        self.links.sort()


def _write(root: Path, name: str, text: str) -> None:
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / name).write_text(text, encoding="utf-8")


with description("a markdown link between two files the graph reads"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        for name, text in ((_BOARD, _BOARD_MAP), (_SHELF, _SHELF_MAP), (_MODEL, _BOARD_MODEL)):
            _write(self.root, name, text)
        self.graph = _read(self.root)

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that the graph has read"):
        with it("should link the File node of each file to the File node of each file it links to, once each, across practices"):
            expect(_links(self.graph)).to(
                equal(
                    [
                        ("clean_engineering", _MODEL, "stories", _BOARD),
                        ("stories", _BOARD, "stories", _SHELF),
                        ("stories", _SHELF, "stories", _BOARD),
                    ]
                )
            )

    with context("whose target, read by another practice, was written again and refreshed"):
        with before.all:
            _write(self.root, _BOARD, _BOARD_MAP.replace("Open Board", "Show Board"))
            with _ResolvesOf(self.root / _BOARD) as self.board:
                self.graph.refresh([str(self.root / _BOARD)])
            self.fresh = _read(self.root)

        with it("should hold the links a fresh read holds"):
            expect(_links(self.graph)).to(equal(_links(self.fresh)))

        # Card a9d45fb6a011: every link resolved the path of the file it names, 1,125 resolves and about 0.08 s of the
        # story map edited by hand on this repository, where 124 story files each link to the map.
        with it("should resolve the path of the file both the shelf's map and the model link to once"):
            expect(self.board.resolved).to(equal(1))

    with context("whose target was added and refreshed"):
        with before.all:
            _write(self.root, _TILL, _TILL_MAP)
            self.graph.refresh([str(self.root / _TILL)])
            self.fresh = _read(self.root)

        with it("should hold the links a fresh read holds"):
            expect(_links(self.graph)).to(equal(_links(self.fresh)))

    with context("whose file was written to link to nothing and refreshed"):
        with before.all:
            _write(self.root, _MODEL, _BOARD_MODEL.replace("Stories: [board map](story-map.md); payment: [till map](../../till/.context/story-map.md).", "No links."))
            self.graph.refresh([str(self.root / _MODEL)])
            self.fresh = _read(self.root)

        with it("should hold the links a fresh read holds"):
            expect(_links(self.graph)).to(equal(_links(self.fresh)))

    with context("one of whose targets was written again and refreshed, beside a file it links to that was not"):
        with before.all:
            _write(self.root, _SHELF, _SHELF_MAP.replace("Fill Shelf", "Stack Shelf"))
            with _LinksFollowed() as self.followed:
                self.graph.refresh([str(self.root / _SHELF)])
            self.fresh = _read(self.root)

        # Card 400e2767a734: a refresh of a UX map or a domain model followed every link of each file that named it, 876
        # links on this repository, where only those to the file read again can reach anything new.
        with it("should follow only the links of the file read again and the links to it"):
            expect(self.followed.links).to(equal([(_BOARD, "../../shelf/.context/story-map.md"), (_SHELF, "../../board/.context/story-map.md")]))

        with it("should hold the links a fresh read holds"):
            expect(_links(self.graph)).to(equal(_links(self.fresh)))

        with it("should keep on the linking file the link to the file not there"):
            board = self.graph.practices.opened["stories"].reading.in_graph.file_node(_BOARD)
            expect([missing["link"] for missing in board.get_fact("missing_links") or []]).to(equal(["notes.txt"]))

    with context("whose file an edit wrote other links in, drawn again with no refresh"):
        with before.all:
            _write(self.root, _SHELF, _SHELF_MAP.replace("the [board](../../board/.context/story-map.md)", "the [till](../../till/.context/story-map.md) and [the list](list.txt)"))
            self.shelf = self.graph.practices.opened["stories"].reading.in_graph.file_node(_SHELF)
            # Drawn twice, as two edits of one batch draw them.
            for _edit in range(2):
                DocumentLinks(self.graph, list(self.graph.practices.opened.values())).drawn_again(self.shelf)
            self.fresh = _read(self.root)

        with it("should hold the links a fresh read holds, none of those removed and none twice"):
            expect(_links(self.graph)).to(equal(_links(self.fresh)))
            expect([end for end in _links(self.graph) if end[1] == _SHELF]).to(equal([("stories", _SHELF, "stories", _TILL)]))

        with it("should keep on the linking file the link to the file not there"):
            expect([missing["link"] for missing in self.shelf.get_fact("missing_links") or []]).to(equal(["list.txt"]))


# Seed (card 81a03d844366): a folder of code whose .context holds two model documents, each declaring a class the code
# does not hold, the first linking to the second; a load names the folder, whose files leave out its .context.
_LANES = "board/.context/lanes-model.md"
_COLUMNS = "board/.context/columns-model.md"
_LANES_MODEL = "# lanes\n\nColumns are in the [columns model](columns-model.md).\n\n## **Lane** <<Entity>>\n\nA lane.\n\n+ Lane()\n------\n"
_COLUMNS_MODEL = "# columns\n\n## **Column** <<Entity>>\n\nA column.\n\n+ Column()\n------\n"


def _folder_read(root: Path) -> Graph:
    """The graph a fresh load of the board folder holds."""
    graph = Graph()
    graph.load_files(str(root), ["clean_engineering"], ["board"])
    return graph


with description("a markdown link between two model documents in the .context of a folder the graph loads"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        for name, text in ((_LANES, _LANES_MODEL), (_COLUMNS, _COLUMNS_MODEL), ("board/board.ts", "export class Board {\n  constructor() {}\n}\n")):
            _write(self.root, name, text)
        self.graph = _folder_read(self.root)

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that the load has read"):
        with it("should link the File node of the first to the File node of the second"):
            expect(_links(self.graph)).to(equal([("clean_engineering", _LANES, "clean_engineering", _COLUMNS)]))

    with context("whose file was refreshed as it is"):
        with before.all:
            self.graph.refresh([str(self.root / _LANES)])

        with it("should hold the links the load held"):
            expect(_links(self.graph)).to(equal(_links(_folder_read(self.root))))


_STOCK = "shelf/.context/story-map.md"
# Seed: a board map whose third line links to the shelf map's Stock Shelf epic, whose fourth links to a heading the
# shelf map does not have, and whose fifth to a file not there.
_LINKING_MAP = (
    "# Story Map — Board\n\n"
    "Stock comes from the [shelf epic](../../shelf/.context/story-map.md#e-stock-shelf).\n"
    "Returns go to the [returns epic](../../shelf/.context/story-map.md#e-take-returns).\n"
    "Prices are kept in [the price list](../prices/list.md).\n\n"
    "# (E) Move Work On Board\n\n## (E) Display Board\n\n### (S) Person --> Open Board\n"
)


def _link_edges(graph: Graph) -> list:
    """Each links edge from the board map: the type and first line of the node it reaches, the lines it is named on,
    and the words the link writes on each."""
    return sorted(
        (edge.child.type, edge.child.source.start_line, edge.named_on, edge.facts.get("link_words", []))
        for practice in graph.practices.opened.values()
        for edge in practice.reading.in_graph.edge_index.of("links")
        if edge.parent.source.file == _BOARD
    )


def _missing_links(graph: Graph) -> list:
    """What the board map's File node records of the links it writes whose target is not there."""
    board = graph.practices.opened["stories"].reading.in_graph.file_node(_BOARD)
    return board.get_fact("missing_links") or []


with description("a markdown link to a heading of a file the graph reads"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        for name, text in ((_BOARD, _LINKING_MAP), (_STOCK, _SHELF_MAP)):
            _write(self.root, name, text)
        self.graph = _read(self.root)

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that the target's practice read a node from"):
        with it("should reach the node read from that heading, on the line the link is written, with the link's words"):
            expect(_link_edges(self.graph)).to(equal([("Epic", 5, [3], ["3 shelf epic"])]))

    with context("that names a heading its target does not have, or a file not there"):
        with it("should record on the linking file each missing target, with its line, its words and what is missing"):
            expect(_missing_links(self.graph)).to(
                equal(
                    [
                        {"line": 4, "words": "returns epic", "link": "../../shelf/.context/story-map.md#e-take-returns", "missing": f"{_SHELF} has no heading #e-take-returns"},
                        {"line": 5, "words": "the price list", "link": "../prices/list.md", "missing": "board/prices/list.md is not there"},
                    ]
                )
            )
