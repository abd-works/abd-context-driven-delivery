"""How the CDD architecture pattern takes part in the graph, on the Clean Engineering practice: each practice of the
working copy becomes a node linked to the parts that make it up (its document, formats, graph reading, and node schema);
a file that reads a model's text outside the readings becomes a node carrying those calls; and each file that reaches
the domain from outside Python (a route, a node tier, a hand-written adapter, an annotated toolset) becomes a node
carrying the facts its rules read."""

from __future__ import annotations

import copy
import os
from pathlib import Path, PurePosixPath

from harness.graph.edge import EdgeType
from harness.graph.graph import Graph, PracticeNodes
from harness.graph.pattern_overlays import GraphOverlay
from harness.graph.skipped_folders import scanned_files

from cdd_guidance.patterns.cdd_architecture.access_facts import AccessFile
from cdd_guidance.patterns.cdd_architecture.practice_facts import ModelParseFile, PracticeFile
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

_TEXT_SUFFIXES = frozenset({".py", ".ts", ".tsx"})


class CddArchitectureOverlay(GraphOverlay):
    # A practice's parts sit under it in the explorer tree.
    direct_kinds = frozenset({"describedBy", "formats", "reading", "declares", "buildsOn"})

    def candidate_files(self, root: Path) -> list[Path]:
        """Every file a scan of the working copy at root lists: the overlay reads them all for practices, model reads, and
        the files of its access tiers."""
        return scanned_files(Path(root).resolve())

    def read(self, graph: Graph) -> None:
        practice = graph.practices.loaded(CleanEngineering)
        if not graph.folder or practice is None:
            return
        root = Path(graph.folder)
        nodes = graph.practices.part_of(practice)
        for file in scanned_files(root):
            if file.suffix in _TEXT_SUFFIXES:
                self._read_file(graph, nodes, root, file)

    def _read_file(self, graph: Graph, nodes: PracticeNodes, root: Path, file: Path) -> None:
        parsed = PARSED_FILES.of(file, file.relative_to(root).as_posix())
        for node_type, facts in parsed.facts:
            nodes.add_file(node_type, parsed.relative, file.name).set_facts(copy.deepcopy(facts))
        if parsed.practice_text is not None:
            practice = PracticeFile(parsed.relative, parsed.practice_text, root)
            if practice.node_type:
                self._practice(graph, nodes, practice, file.name)

    def _practice(self, graph: Graph, nodes: PracticeNodes, practice: PracticeFile, name: str) -> None:
        node = nodes.add_file(practice.node_type, practice.relative, name)
        node.set_facts(practice.facts)
        for kind, node_type, relative in practice.parts:
            part = nodes.add_file(node_type, relative, PurePosixPath(relative).name)
            graph.edges.record(EdgeType.from_kind(kind, self.display_of(kind)), node, part)


class ParsedFile:
    """What one text file of the working copy says to the overlay, worked out from its text alone: the node of each kind
    it makes, with its facts, and its text when it sits where a practice's module sits, which is read as a practice on
    each read, with the practice it builds on and its parts looked for beside it, since those can be added or removed
    without the module changing."""

    def __init__(self, relative: str, text: str) -> None:
        self.relative = relative
        access, parse = AccessFile(relative, text), ModelParseFile(relative, text)
        self.facts = [(made.node_type, made.facts) for made in (access, parse) if made.node_type]
        self.practice_text = text if PracticeFile(relative, text, Path(".")).is_module else None


class ParsedFiles:
    """Each text file's *ParsedFile*, kept by the file's path with its modification time and size, so a refresh after
    one file changed parses that file alone: every refresh read and parsed every .py, .ts and .tsx file of this
    repository again, about a second each time (card 2f5349326f11). The kept graph worker keeps one for its life."""

    def __init__(self) -> None:
        self._kept: dict[Path, tuple[tuple[int, int], ParsedFile]] = {}

    def of(self, file: Path, relative: str) -> ParsedFile:
        """What file, at relative from the working copy's root, says now: kept while its time and size are those it
        was parsed at."""
        status = os.stat(file)
        stamp = (status.st_mtime_ns, status.st_size)
        kept = self._kept.get(file)
        if kept is not None and kept[0] == stamp and kept[1].relative == relative:
            return kept[1]
        parsed = ParsedFile(relative, file.read_text(encoding="utf-8", errors="replace"))
        self._kept[file] = (stamp, parsed)
        return parsed

    def forget(self) -> None:
        """Forget every file parsed, so each is parsed again when next read."""
        self._kept.clear()


PARSED_FILES = ParsedFiles()
