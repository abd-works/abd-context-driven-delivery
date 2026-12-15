"""The CDD architecture overlay's read of a working copy: each text file's facts are parsed once and kept by the file's
path, modification time and size, so a refresh after one file changed parses that file alone (card 2f5349326f11, where
every refresh read and parsed every .py, .ts and .tsx file of this repository again, about a second each time)."""

import os
from unittest.mock import patch

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.patterns.cdd_architecture import graph_overlay
from cdd_guidance.patterns.cdd_architecture.cdd_architecture import CddArchitecture
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from harness.graph.rule_fixture import RuleFixture

# A view that parses the story map itself, which the overlay makes a model-parse node of.
_PARSING_VIEW = "def shown():\n    return StoryMap().parse(text)\n"
_PLAIN = "class Shelf:\n    count: int\n"
_NOTES = "# Notes\n\nThe shelf counts books.\n"


class _CountedParses:
    """The files the overlay parses while the block runs, each by its path from the working copy's root."""

    def __init__(self) -> None:
        self.parsed: list[str] = []
        self._made = graph_overlay.ModelParseFile

    def __enter__(self) -> "_CountedParses":
        made = self._made

        def counted(relative: str, text: str) -> object:
            self.parsed.append(relative)
            return made(relative, text)

        self._patch = patch.object(graph_overlay, "ModelParseFile", counted)
        self._patch.__enter__()
        return self

    def __exit__(self, *raised: object) -> None:
        self._patch.__exit__(*raised)


def _parse_nodes(fixture: RuleFixture) -> list[str]:
    """The model-parse nodes the overlay put on the fixture's graph, by file."""
    practice = fixture.practice.reading.graph.practices.loaded(CleanEngineering)
    return sorted(node.source.file for node in practice.reading.in_graph.nodes("ArchModelParse"))


def _refreshed(fixture: RuleFixture, file: str, text: str) -> list[str]:
    """The files the overlay parses as the fixture's graph is refreshed after file is written as text."""
    graph = fixture.practice.reading.graph
    graph.applied_patterns.apply(["cdd_architecture"])
    (fixture.root / file).write_text(text, encoding="utf-8")
    with _CountedParses() as counted:
        graph.refresh([str(fixture.root / file)])
    return counted.parsed


def _read(fixture: RuleFixture) -> list[str]:
    """The files the overlay parses as it reads the fixture's working copy."""
    with _CountedParses() as counted:
        CddArchitecture().graph_overlay.read(fixture.practice.reading.graph)
    return counted.parsed


with description("the CDD architecture overlay reading a working copy again") as self:
    with before.each:
        graph_overlay.PARSED_FILES.forget()
        self.fixture = RuleFixture(CleanEngineering, {"views/story_view.py": _PARSING_VIEW, "shop/shelf.py": _PLAIN, "docs/notes.md": _NOTES})
        _read(self.fixture)

    with after.each:
        graph_overlay.PARSED_FILES.forget()

    with context("with every file as it read it"):
        with it("should parse no file again"):
            expect(_read(self.fixture)).to(equal([]))

        with it("should still hold the node of each file it parsed before"):
            _read(self.fixture)
            expect(_parse_nodes(self.fixture)).to(equal(["views/story_view.py"]))

    with context("after a listed file is gone before it is read"):
        with before.each:
            graph_overlay.PARSED_FILES.forget()
            real_stat = os.stat
            gone = self.fixture.root / "shop" / "shelf.py"

            def stat(path, *args, **kwargs):
                if str(path) == str(gone):
                    raise FileNotFoundError(3, "The system cannot find the path specified", str(path))
                return real_stat(path, *args, **kwargs)

            self.patch = patch.object(graph_overlay.os, "stat", stat)
            self.patch.start()

        with after.each:
            self.patch.stop()

        with it("should go on and read the other files"):
            expect(_read(self.fixture)).to(equal(["views/story_view.py"]))

        with it("should name the file it passed over"):
            _read(self.fixture)
            expect(graph_overlay.PARSED_FILES.passed_over).to(equal({"shop/shelf.py"}))

    with context("after one file changed"):
        with before.each:
            changed = self.fixture.root / "shop" / "shelf.py"
            changed.write_text(_PLAIN + "    shelved: int\n", encoding="utf-8")
            stamp = changed.stat()
            os.utime(changed, ns=(stamp.st_atime_ns, stamp.st_mtime_ns + 1_000_000_000))

        with it("should parse that file alone"):
            expect(_read(self.fixture)).to(equal(["shop/shelf.py"]))

    # Card 2f5349326f11: the first story map described by hand after a restart parsed every .py, .ts and .tsx file of this
    # repository, 2,250 files, about a second and a half, though the graph opened from its saved file held each one's
    # nodes and the refresh named none of them.
    with context("refreshed after a document changed, in a process that parsed no file yet"):
        with before.each:
            graph_overlay.PARSED_FILES.forget()
            self.parsed = _refreshed(self.fixture, "docs/notes.md", _NOTES + "\nAnd shelves them.\n")

        with it("should parse no file"):
            expect(self.parsed).to(equal([]))

        with it("should still hold the node of each file it parsed before"):
            expect(_parse_nodes(self.fixture)).to(equal(["views/story_view.py"]))
