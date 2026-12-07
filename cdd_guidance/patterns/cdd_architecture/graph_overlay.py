"""How the CDD architecture pattern takes part in the graph, on the Clean Engineering practice: each practice of the
working copy becomes a node linked to the parts that make it up (its document, formats, graph reading, and node schema);
a file that reads a model's text outside the readings becomes a node carrying those calls; and each file that reaches
the domain from outside Python (a route, a node tier, a hand-written adapter, an annotated toolset) becomes a node
carrying the facts its rules read."""

from __future__ import annotations

from pathlib import Path, PurePosixPath

from harness.graph.edge import EdgeType
from harness.graph.graph import Graph, PracticeNodes
from harness.graph.pattern_overlays import GraphOverlay
from harness.graph.skipped_folders import scanned_files

from cdd_guidance.patterns.cdd_architecture.access_facts import AccessFile
from cdd_guidance.patterns.cdd_architecture.practice_facts import ModelParseFile, PracticeFile
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

_TEXT_SUFFIXES = frozenset({".py", ".ts", ".tsx"})


class CddArchitectureOverlay(GraphOverlay):  # id:cl-v2s1iw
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
        relative = file.relative_to(root).as_posix()
        text = file.read_text(encoding="utf-8", errors="replace")
        access = AccessFile(relative, text)
        if access.node_type:
            nodes.add_file(access.node_type, relative, file.name).set_facts(access.facts)
        parse = ModelParseFile(relative, text)
        if parse.node_type:
            nodes.add_file(parse.node_type, relative, file.name).set_facts(parse.facts)
        practice = PracticeFile(relative, text, root)
        if practice.node_type:
            self._practice(graph, nodes, practice, file.name)

    def _practice(self, graph: Graph, nodes: PracticeNodes, practice: PracticeFile, name: str) -> None:
        node = nodes.add_file(practice.node_type, practice.relative, name)
        node.set_facts(practice.facts)
        for kind, node_type, relative in practice.parts:
            part = nodes.add_file(node_type, relative, PurePosixPath(relative).name)
            graph.edges.record(EdgeType.from_kind(kind, self.display_of(kind)), node, part)
