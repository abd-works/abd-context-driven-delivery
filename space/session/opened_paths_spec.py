"""OpenedPaths - the node paths of a session's areas whose files its graph has read. The graph is faked: opening a path in
the real one is session_filter_heavy_spec.py's."""

from pathlib import Path
from types import SimpleNamespace

from expects import equal, expect
from mamba import before, context, description, it

from space.session.opened_paths import OpenedPaths

_MAP, _SCENARIOS, _NOTES = Path("story-map.md"), Path("pay_story.test.md"), Path("notes.txt")
_PAY = {"stories": ["sell-books/pay"]}
# The files on the disk, each with when it was written and its size.
_STAMPS = {_MAP: (1, 10), _SCENARIOS: (1, 20), _NOTES: (1, 30)}


class ReadsByName:
    """Fake: the reads of a graph opened by names, where the scenarios file is what holds every path, noting each path it
    looks for and the files it has read."""

    def __init__(self) -> None:
        self.opened_by_names = True
        self.looked_for: list[str] = []
        self.read = {_MAP}

    def files_toward(self, practice_key: str, read_path: str) -> list[Path]:
        self.looked_for.append(read_path)
        return [_SCENARIOS]

    def open_files(self, files: list[Path]) -> None:
        self.read.update(files)

    def has_read(self, file: Path) -> bool:
        return file in self.read


class FakedGraph:
    """Fake: a graph whose practices are asked for by key."""

    def __init__(self, reads: ReadsByName, practices: SimpleNamespace) -> None:
        self.reads, self.practices = reads, practices


def graph_read_by(reads: ReadsByName) -> FakedGraph:
    """Fake: a graph whose Stories reads markdown files alone."""
    stories = SimpleNamespace(reading=SimpleNamespace(may_read=lambda files: any(file.suffix == ".md" for file in files)))
    return FakedGraph(reads, SimpleNamespace(named=lambda key: stories))


# Card 0bcd3fe6578c: finding the files behind 499 paths took over 4 s of every list the File Explorer waited for.
with description("the paths of a session's areas, opened in its graph") as self:
    with before.each:
        self.reads = ReadsByName()
        self.graph = graph_read_by(self.reads)
        self.opened = OpenedPaths()
        self.opened.open(self.graph, _PAY, dict(_STAMPS))

    def looked_for_again(self, stamps: dict, graph: FakedGraph | None = None, paths: dict = _PAY) -> list[str]:
        self.reads.looked_for.clear()
        self.opened.open(graph or self.graph, paths, stamps)
        return self.reads.looked_for

    with it("should have the graph read the files behind them"):
        expect(self.reads.read).to(equal({_MAP, _SCENARIOS}))

    with context("then opened again with nothing changed"):
        with it("should look for no file"):
            expect(self.looked_for_again(dict(_STAMPS))).to(equal([]))

    with context("then opened with a path added to an area"):
        with it("should look for that path's files alone"):
            expect(self.looked_for_again(dict(_STAMPS), paths={"stories": [*_PAY["stories"], "sell-books/refund"]})).to(equal(["sell-books/refund"]))

    with context("then opened with a file added that the practice may read"):
        with it("should look again, since the new file may hold one of them"):
            expect(self.looked_for_again({**_STAMPS, Path("refund_story.test.md"): (2, 5)})).to(equal(_PAY["stories"]))

    with context("then opened with a file changed that the practice does not read"):
        with it("should look for no file"):
            expect(self.looked_for_again({**_STAMPS, _NOTES: (2, 31)})).to(equal([]))

    with context("then opened with a file changed that the graph has read, which its refresh keeps right"):
        with it("should look for no file"):
            expect(self.looked_for_again({**_STAMPS, _SCENARIOS: (2, 21)})).to(equal([]))

    with context("then opened once the graph let go of a file it read for them"):
        with it("should look again"):
            self.reads.read.discard(_SCENARIOS)
            expect(self.looked_for_again(dict(_STAMPS))).to(equal(_PAY["stories"]))

    with context("then opened in a graph made anew"):
        with it("should look again"):
            expect(self.looked_for_again(dict(_STAMPS), graph=graph_read_by(self.reads))).to(equal(_PAY["stories"]))

    with context("in a graph that holds every file already"):
        with it("should look for no file"):
            self.reads.opened_by_names = False
            expect(self.looked_for_again(dict(_STAMPS), graph=graph_read_by(self.reads))).to(equal([]))
