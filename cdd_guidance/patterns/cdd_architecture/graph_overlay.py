"""How the CDD architecture pattern takes part in the graph, on the Clean Engineering practice: each practice of the
working copy becomes a node linked to the parts that make it up (its document, formats, graph reading, and node schema);
a file that reads a model's text outside the readings becomes a node carrying those calls; and each file that reaches
the domain from outside Python (a route, a node tier, a hand-written adapter, an annotated toolset) becomes a node
carrying the facts its rules read."""

from __future__ import annotations

import copy
import functools
import logging
import os
from pathlib import Path, PurePosixPath

from harness.graph.edge import EdgeType
from harness.graph.file_lines import text_at
from harness.graph.graph import Graph, PracticeNodes
from harness.graph.kept_scans import KeptScans
from harness.graph.pattern_overlays import GraphOverlay
from harness.graph.skipped_folders import scanned_files
from harness.process.texts_waiting import mark_waiting

from cdd_guidance.patterns.cdd_architecture.access_facts import AccessFile
from cdd_guidance.patterns.cdd_architecture.layer_facts import GeneratedModels, LayerFile, ScriptPlaceFile
from cdd_guidance.patterns.cdd_architecture.practice_facts import ModelParseFile, PracticeFile, sits_where_a_practice_module_sits
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

LOG = logging.getLogger(__name__)
_TEXT_SUFFIXES = frozenset({".py", ".ts", ".tsx"})


class CddArchitectureOverlay(GraphOverlay):
    # A practice's parts sit under it in the explorer tree.
    direct_kinds = frozenset({"describedBy", "formats", "reading", "declares", "buildsOn"})

    def candidate_files(self, root: Path) -> list[Path]:
        """Every file a scan of the working copy at root lists: the overlay reads them all for practices, model reads, and
        the files of its access tiers."""
        return scanned_files(Path(root).resolve())

    def read(self, graph: Graph) -> None:
        """Read each text file of the working copy, as the scan of it kept from the last read lists them (*KeptScans*).
        A refresh of named files reads only those it names and each practice's module, whose parts and the practice it
        builds on may be among them: the graph still holds the nodes every other file gave it, since only a file the
        refresh names loses its nodes, and no practice reads such a file again either. Scanning the working copy and
        asking each of its 2,185 code files whether it changed was the whole of a refresh's read here, about a tenth of
        a second, and the first story map described by hand after a restart parsed each of its 2,250 files, about a
        second and a half (card 2f5349326f11)."""
        practice = graph.practices.loaded(CleanEngineering)
        if not graph.folder or practice is None:
            return
        root = Path(graph.folder)
        nodes = graph.practices.part_of(practice)
        named = _named_files(graph, root)
        start = len(str(root))
        models = GeneratedModels.at(root)
        for file in KeptScans.of(graph).files(graph.scope, root):
            if file.suffix in _TEXT_SUFFIXES:
                relative = str(file)[start:].lstrip("\\/").replace("\\", "/")
                if named is None or os.path.normcase(relative) in named or sits_where_a_practice_module_sits(PurePosixPath(relative)):
                    self._read_file(graph, nodes, root, file, relative, named, models)

    def _read_file(self, graph: Graph, nodes: PracticeNodes, root: Path, file: Path, relative: str, named: set[str] | None, models: GeneratedModels) -> None:
        parsed = PARSED_FILES.of(file, relative, models, asked=named is None or os.path.normcase(relative) in named)
        if parsed is None:
            return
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

    def __init__(self, relative: str, text: str, models: GeneratedModels, root: Path) -> None:
        self.relative = relative
        made_of = (AccessFile(relative, text), ModelParseFile(relative, text), LayerFile(relative, text, models),
                   ScriptPlaceFile(relative, text, _holds(root)))
        self.facts = [(made.node_type, made.facts) for made in made_of if made.node_type]
        self.practice_text = text if PracticeFile(relative, text, Path(".")).is_module else None


class ParsedFiles:
    """Each text file's *ParsedFile*, kept by the file's path with its modification time and size, so a refresh after
    one file changed parses that file alone: every refresh read and parsed every .py, .ts and .tsx file of this
    repository again, about a second each time (card 2f5349326f11)."""

    def __init__(self) -> None:
        self._kept: dict[Path, tuple[tuple[int, int], ParsedFile]] = {}
        self.passed_over: set[str] = set()

    def of(self, file: Path, relative: str, models: GeneratedModels, asked: bool = True) -> ParsedFile | None:
        """What file, at relative from the working copy's root, says now: kept while its time and size are those it
        was parsed at; kept unasked, when not asked, once it was parsed at relative. A file the scan lists but the
        system cannot stat or read (gone, renamed since the listing, or a path too long) is passed over: none, named in
        passed_over and in the log, so one such file does not end the read."""
        kept = self._kept.get(file)
        if not asked and kept is not None and kept[1].relative == relative:
            return kept[1]
        try:
            status = os.stat(file)
            # A TypeScript file is parsed again when the generated models change, since they say which of its lines keep
            # or read nodes.
            stamp = (status.st_mtime_ns, status.st_size, mark_waiting(file), models.stamp if file.suffix in (".ts", ".tsx") else None)
            if kept is not None and kept[0] == stamp and kept[1].relative == relative:
                return kept[1]
            text = text_at(file, errors="replace")
        except OSError as unreadable:
            self._kept.pop(file, None)
            self.passed_over.add(relative)
            LOG.warning("the architecture overlay passed over %s, which it could not read: %s", relative, unreadable)
            return None
        parsed = ParsedFile(relative, text, models, Path(str(file)[: len(str(file)) - len(relative)]))
        self._kept[file] = (stamp, parsed)
        return parsed

    def forget(self) -> None:
        """Forget every file parsed, so each is parsed again when next read."""
        self._kept.clear()
        self.passed_over.clear()
        _holds.cache_clear()


PARSED_FILES = ParsedFiles()


@functools.lru_cache(maxsize=8)
def _holds(root: Path):
    """Whether a folder of the working copy at root, from root, holds a file of the name asked, such as __init__.py,
    each folder asked once: every TypeScript file of a package asks the same few folders."""

    @functools.lru_cache(maxsize=None)
    def holds(folder: str, name: str) -> bool:
        return os.path.isfile(os.path.join(root, folder, name))

    return holds


def _named_files(graph: Graph, root: Path) -> set[str] | None:
    """The files the read under way names, each by its path from root in the case the system compares paths by; none on
    a whole read, or when it names a folder, whose files are then each asked whether they changed."""
    named = graph.scope.named
    if named is None:
        return None
    top = root.resolve()
    found: set[str] = set()
    for path in named:
        if path.is_dir():
            return None
        if path == top or top in path.parents:
            found.add(os.path.normcase(str(path.relative_to(top))))
    return found
