"""OpenedPaths - the node paths of a session's areas whose files its graph has read. The graph is faked: opening a path in
the real one is session_filter_heavy_spec.py's."""

from pathlib import Path
from types import SimpleNamespace

from expects import equal, expect
from mamba import before, context, description, it

from space.session.opened_paths import OpenedPaths

_MAP, _SCENARIOS, _NOTES = Path("story-map.md"), Path("pay_story.test.md"), Path("notes.txt")
_REFUND = Path("refund_story.test.md")
_PAY = {"stories": ["sell-books/pay"]}
# The files on the disk, each with when it was written and its size.
_STAMPS = {_MAP: (1, 10), _SCENARIOS: (1, 20), _NOTES: (1, 30)}


class ReadsByName:
    """Fake: the reads of a graph opened by names, where the scenarios file is what holds every path, noting each path it
    looks for and the files it has read."""

    def __init__(self) -> None:
        self.opened_by_names = True
        self.looked_for: list[str] = []
        self.opened: list[list[Path]] = []
        self.read = {_MAP}
        # The files behind each path, the scenarios file alone for one not named.
        self.behind: dict[str, list[Path]] = {}

    def files_toward(self, practice_key: str, read_path: str) -> list[Path]:
        self.looked_for.append(read_path)
        return self.behind.get(read_path, [_SCENARIOS])

    def open_files(self, files: list[Path]) -> None:
        self.opened.append(files)
        self.read.update(files)

    def has_read(self, file: Path) -> bool:
        return file in self.read


class FakedGraph:
    """Fake: a graph whose practices are asked for by key."""

    def __init__(self, reads: ReadsByName, practices: SimpleNamespace) -> None:
        self.reads, self.practices = reads, practices


def graph_read_by(reads: ReadsByName, held: set[str]) -> FakedGraph:
    """Fake: a graph whose Stories reads markdown files alone and holds a node at each path of held."""
    in_graph = SimpleNamespace(nodes_at_path=lambda path: [path] if path in held else [])
    stories = SimpleNamespace(reading=SimpleNamespace(in_graph=in_graph, may_read=lambda files: any(file.suffix == ".md" for file in files)))
    return FakedGraph(reads, SimpleNamespace(named=lambda key: stories))


# Card 0bcd3fe6578c: finding the files behind 499 paths took over 4 s of every list the File Explorer waited for.
with description("the paths of a session's areas, opened in its graph") as self:
    with before.each:
        self.reads = ReadsByName()
        self.held = set(_PAY["stories"])
        self.graph = graph_read_by(self.reads, self.held)
        self.opened = OpenedPaths()
        self.opened.open(self.graph, _PAY, dict(_STAMPS))

    def looked_for_again(self, stamps: dict, graph: FakedGraph | None = None, paths: dict = _PAY) -> list[str]:
        self.reads.looked_for.clear()
        self.opened.open(graph or self.graph, paths, stamps)
        return self.reads.looked_for

    with it("should have the graph read the files behind them"):
        expect(self.reads.read).to(equal({_MAP, _SCENARIOS}))

    # Read one after another, the paths of one session's areas had the graph link everything it holds again for each, two
    # minutes of the first list after a server starts.
    with context("with two paths, each behind a file of its own"):
        with before.each:
            self.reads = ReadsByName()
            self.reads.behind = {"sell-books/pay": [_SCENARIOS], "sell-books/refund": [_REFUND]}
            self.paths = {"stories": ["sell-books/pay", "sell-books/refund"]}

        with it("should have the graph read both files in one read"):
            OpenedPaths().open(graph_read_by(self.reads, set(self.paths["stories"])), self.paths, dict(_STAMPS))
            expect(self.reads.opened).to(equal([[_SCENARIOS, _REFUND]]))

        with it("should look once more for one the graph still holds no node at, now it read the file above it"):
            OpenedPaths().open(graph_read_by(self.reads, {"sell-books/pay"}), self.paths, dict(_STAMPS))
            expect(self.reads.looked_for).to(equal([*self.paths["stories"], "sell-books/refund"]))

    with context("then opened again with nothing changed"):
        with it("should look for no file"):
            expect(self.looked_for_again(dict(_STAMPS))).to(equal([]))

    with context("then opened with a path added to an area"):
        with it("should look for that path's files alone"):
            expect(self.looked_for_again(dict(_STAMPS), paths={"stories": [*_PAY["stories"], "sell-books/refund"]})).to(equal(["sell-books/refund"]))

    with context("then opened with a file added that may hold one the graph holds no node at"):
        with before.each:
            self.held.discard(_PAY["stories"][0])

        with it("should look for it again, since the new file may hold it"):
            expect(self.looked_for_again({**_STAMPS, _REFUND: (2, 5)})).to(equal(_PAY["stories"]))

        with it("should look for it again once a file that may hold it changes"):
            expect(self.looked_for_again({**_STAMPS, _SCENARIOS: (2, 21)})).to(equal(_PAY["stories"]))

        with it("should look for no file once only a file the practice does not read changes"):
            expect(self.looked_for_again({**_STAMPS, _NOTES: (2, 31)})).to(equal([]))

    # Robots save files all day, and each save opened every path again, 3 s of the next list.
    with context("then opened with a file changed while the graph holds a node at each"):
        with it("should look for no file"):
            expect(self.looked_for_again({**_STAMPS, _SCENARIOS: (2, 21)})).to(equal([]))

    with context("then opened once the graph let go of a file it read for them"):
        with it("should look again"):
            self.reads.read.discard(_SCENARIOS)
            expect(self.looked_for_again(dict(_STAMPS))).to(equal(_PAY["stories"]))

    with context("then opened in a graph made anew"):
        with it("should look again"):
            expect(self.looked_for_again(dict(_STAMPS), graph=graph_read_by(self.reads, self.held))).to(equal(_PAY["stories"]))

    with context("in a graph that holds every file already"):
        with it("should look for no file"):
            self.reads.opened_by_names = False
            expect(self.looked_for_again(dict(_STAMPS), graph=graph_read_by(self.reads, self.held))).to(equal([]))
