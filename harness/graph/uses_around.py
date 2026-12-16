"""UsesAround. The files a check of named files reads beside them on a graph opened by names: what they use and what
uses them, and no other file, so the rules that compare files see what bears on the files named without a read of every
file of the working copy."""

from __future__ import annotations

import re
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from harness.graph.graph_sources import GraphSources
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node

_CODE_SUFFIXES = frozenset({".py", ".ts", ".tsx", ".js", ".jsx", ".mjs"})
# The node that holds what a code file declares outside any class, whose name no other file uses.
_OF_NO_CLASS = "_module"
# The edge that says an operation takes a parameter, whose name nothing outside the operation uses.
_TAKES = "hasParameter"
# A word as ``grep -w`` reads one: letters, digits and underscores.
_WORD = re.compile(r"[A-Za-z0-9_]+")


class FileUses(NamedTuple):
    """What one file a check read bears on beside itself: the files, by their paths from the project, its nodes linked
    with, either way, other than by placing one node under another, and the names it declares that another file may use
    with nothing before them (``_NamedFile.named_alone``). A file whose findings stand is read again when one of those
    files changed, or a changed file names one of those names, since the rules that compare files may then find
    otherwise in it, whatever its own text."""

    linked: frozenset[str] = frozenset()
    declares: frozenset[str] = frozenset()


class UsesAround:
    """The files beside named, files a graph opened by names has read: those their nodes link to, either way, other than
    by placing one node under another, and those of the files a practice reads and the graph has not read yet whose text
    names a class, a function or a heading one of them declares (*NamesInFiles*): a file the graph has read is not
    read again for it, and a folder no reading reads, such as the sessions' records, is not searched (card
    5596f56e27ef). A file may name one and use another of that name; reading it too costs one file, where leaving out a
    file that uses one leaves a broken rule unseen."""

    def __init__(self, graph: Graph, named: list[Path]) -> None:
        self._graph = graph
        self._named = {whole_path(Path(path)) for path in named}

    @property
    def files(self) -> list[Path]:
        """What the named files use, and the files the graph has not read that use them, each a file, none of them named."""
        return sorted(file for file in {*self._used, *self._using} if file not in self._named and file.is_file())

    @cached_property
    def _read(self) -> list[_NamedFile]:
        if self._graph.manifest is None:
            return []
        return [_NamedFile(self._graph, path) for path in sorted(self._named)]

    def of_each(self) -> dict[Path, FileUses]:
        """What each named file bears on beside itself, as the graph read it (*FileUses*)."""
        key = self._graph.manifest.file_key if self._graph.manifest is not None else None
        if key is None:
            return {}
        return {file.path: FileUses(frozenset(key.name_of(each) for each in file.linked if each != file.path), frozenset(file.named_alone)) for file in self._read}

    @property
    def _used(self) -> set[Path]:
        return {each for file in self._read for each in file.linked}

    @property
    def _using(self) -> set[Path]:
        names = {name for file in self._read for name in file.named_alone if name.strip()}
        if not names:
            return set()
        reads = self._graph.reads
        unread = [file for file in map(whole_path, GraphSources(self._graph).files) if file not in self._named and not reads.has_read(file)]
        return set(NamesInFiles(names).files_naming(unread))


class NamesInFiles:
    """The files whose text writes one of names as a whole word, as ``grep -w -F`` finds them: a name that is a word of
    code is looked up among the words of each file, so a search for every name a repository declares reads each file
    once, where ``git grep -w -F`` over this repository for 2,000 names took over a minute and a check of every file,
    which searched for some 8,000, never answered (card 27727cc918f1). A name of several words, such as a heading, is
    looked for in a file that holds each of its words."""

    def __init__(self, names: set[str]) -> None:
        self._words = {name for name in names if _WORD.fullmatch(name)}
        self._phrases = [(name, set(_WORD.findall(name))) for name in sorted(names - self._words)]

    def files_naming(self, files: list[Path]) -> list[Path]:
        """Each of files that writes one of the names; a file that cannot be read writes none."""
        return [file for file in files if self._named_in(file)]

    def _named_in(self, file: Path) -> bool:
        try:
            text = file.read_bytes().decode("utf-8", "replace")
        except OSError:
            return False
        words = set(_WORD.findall(text))
        if not self._words.isdisjoint(words):
            return True
        return any(held <= words and _written_whole(name, text) for name, held in self._phrases)


def _written_whole(name: str, text: str) -> bool:
    """Whether text writes name with no letter, digit or underscore running on from either end of it."""
    found = text.find(name)
    while found >= 0:
        end = found + len(name)
        starts_whole = found == 0 or not (_is_word(text[found - 1]) and _is_word(name[0]))
        ends_whole = end == len(text) or not (_is_word(text[end]) and _is_word(name[-1]))
        if starts_whole and ends_whole:
            return True
        found = text.find(name, found + 1)
    return False


def _is_word(character: str) -> bool:
    return bool(_WORD.fullmatch(character))


class _NamedFile:
    """One file a check names, as the graph read it: its nodes, and the names among them another file uses."""

    def __init__(self, graph: Graph, path: Path) -> None:
        self._graph = graph
        self.path = path

    @cached_property
    def nodes(self) -> list[Node]:
        """The nodes the graph read from it."""
        found = []
        for practice in self._graph.practices.opened.values():
            in_graph = practice.reading.in_graph
            found += [node for file in in_graph.loading.from_root([self.path]) for node in in_graph.naming_lines_of(file)]
        return found

    @cached_property
    def linked(self) -> set[Path]:
        """The files of each node its nodes link with, either way, other than by placing one under another."""
        indexes = [practice.reading.in_graph.edge_index for practice in self._graph.practices.opened.values()]
        found = set()
        for node in self.nodes:
            edges = [*node.practice.reading.in_graph.edge_index.leaving(node), *(edge for index in indexes for edge in index.reaching(node))]
            found |= {self._file_of(edge.child if edge.parent is node else edge.parent) for edge in edges if edge.display != "direct"}
        return found - {None}

    def _file_of(self, node: Node) -> Path | None:
        if node.source is None or not node.source.file:
            return None
        return whole_path(Path(node.practice.reading.in_graph.source_root_path or self._graph.folder, node.source.file))

    @property
    def named_alone(self) -> set[str]:
        """The names among them another file uses with nothing before them: a class, or an operation of no class; of a
        document, those that are not one lower-case word, which any text may hold."""
        names = {node.name.split("(")[0].strip() for node in self.nodes if not self._is_member(node)} - {_OF_NO_CLASS}
        return names if self.path.suffix in _CODE_SUFFIXES else {name for name in names if not name.islower()}

    @staticmethod
    def _is_member(node: Node) -> bool:
        reaching = node.practice.reading.in_graph.edge_index.reaching(node)
        return any(
            edge.kind == _TAKES or (edge.display != "relationship" and edge.parent.source is not None and edge.parent.source.file == node.source.file and edge.parent.name != _OF_NO_CLASS)
            for edge in reaching
        )
