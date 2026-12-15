"""SeedGraph. The repository's saved graph a checkout's graph starts from when it has none of its own (CDR 0007): a
new ticket worktree, or a new session, holds the graph another checkout of the same repository saved, moved under its
own folder, and then reads again only the files whose content differs, instead of reading the whole repository.

A saved graph names its checkout in a few places only: the folder each practice was read from, and its manifest (the
project, and each practice's folder in the graph key). Every node names its file from the practice's folder, so
*CheckoutMove* moves those few paths from the checkout that saved the file to the one reading it, as the records are
read (*MovedRecords*), and the graph then holds what a read of its own checkout would hold, less the files that differ,
which the manifest check reads again (CDR 0005 §3). The overlays stay as saved: each names the folder of a pattern the
CDD code ships, which is the same for every checkout one server serves; a pattern a project keeps in its own folder
then names the other checkout's, which this graph does not apply, so the graph is read whole, saying why.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from harness.graph.graph_manifest import GraphKey, GraphManifest
from harness.graph.saved_graph import SavedGraph, SavedPractice, SavedRecordsTaker

# How a graph key names a practice read under some folders of its root: "<root> under <folder>, <folder>".
_UNDER = " under "
_FOLDER_LIST = ", "


class CheckoutMove:
    """The move of a saved graph from made_in, the checkout that saved it, to reading, the checkout that reads it: a
    path under made_in is named at the same place under reading, in the form it was written in; any other path stays."""

    def __init__(self, made_in: Path, reading: Path) -> None:
        self.made_in = Path(made_in).resolve()
        self.reading = Path(reading).resolve()

    @property
    def moves(self) -> bool:
        """Whether the two checkouts differ, so a path is named anew."""
        return self.made_in != self.reading

    def path(self, text: str) -> str:
        """text, a path, at the same place under reading when it is under made_in, written with the slashes it had;
        text as it is otherwise, empty included."""
        if not text or not self.moves:
            return text
        try:
            below = Path(text).resolve().relative_to(self.made_in)
        except ValueError:
            return text
        moved = self.reading / below
        return moved.as_posix() if "\\" not in text else str(moved)

    def read_from(self, text: str) -> str:
        """A graph key's name of where a practice is read from, "<root>" or "<root> under <folder>, ...", with each
        path moved."""
        root, under, folders = text.partition(_UNDER)
        if not under:
            return self.path(root)
        return f"{self.path(root)}{_UNDER}{_FOLDER_LIST.join(self.path(folder) for folder in folders.split(_FOLDER_LIST))}"

    def manifest(self, manifest: GraphManifest) -> GraphManifest:
        """manifest as the reading checkout keeps it: its project and graph key moved, its files named from the reading
        checkout (``FileKey.moved_to``), and every file to be hashed on the first check, as a manifest read from its
        record is."""
        key = manifest.graph_key
        moved_key = GraphKey(key.shape, {name: self.read_from(root) for name, root in key.practices.items()}, key.overlays)
        return GraphManifest(self.reading, moved_key, manifest.file_key.moved_to(self.reading), manifest.git_key, False)

    def saved(self, saved: SavedGraph) -> SavedGraph:
        """saved as the reading checkout holds it: each practice's folder and its manifest moved."""
        practices = {
            name: SavedPractice.from_fields(name, self.path(practice.source_root), practice.root_facts, practice.nodes, practice.edges, practice.violations)
            for name, practice in saved.practices.items()
        }
        manifest = None if saved.manifest is None else self.manifest(saved.manifest)
        return SavedGraph(saved.overlays, practices, saved.held_beside, manifest, saved.judgment, saved.log_position, saved.rendered)


class MovedRecords:
    """What hands a saved graph's records to taker with each practice's folder moved (*CheckoutMove*); the overlays, a
    node, an edge or a violation are handed on as they are, a node naming its file from its practice's folder."""

    def __init__(self, taker: SavedRecordsTaker, move: CheckoutMove) -> None:
        self._taker = taker
        self._move = move

    def overlays(self, overlays: list[str]) -> None:
        self._taker.overlays(overlays)

    def practice(self, key: str, source_root: str, root_facts: dict[str, Any]) -> bool:
        return self._taker.practice(key, self._move.path(source_root), root_facts)

    def node(self, record: Any) -> None:
        self._taker.node(record)

    def edge(self, record: Any) -> None:
        self._taker.edge(record)

    def violation(self, record: Any) -> None:
        self._taker.violation(record)


class SeedGraph:
    """The saved graph file another checkout of the repository keeps, at path, saved by the checkout made_in: what a
    graph with no saved file of its own starts from (``GraphReads.open_saved``)."""

    def __init__(self, path: Path, made_in: Path) -> None:
        self.path = Path(path)
        self.made_in = Path(made_in)

    def move_to(self, reading: Path) -> CheckoutMove:
        """The move of this seed's graph to the checkout reading."""
        return CheckoutMove(self.made_in, reading)

    def is_there(self) -> bool:
        """Whether the seed's file is there to start from."""
        return self.path.is_file()
