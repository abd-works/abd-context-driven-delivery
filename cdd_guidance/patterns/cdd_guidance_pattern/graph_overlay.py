"""The cdd_guidance_pattern overlay's reading: types the practice's nodes as the overlay's node types, each linked by refines.

It reads after the CDD tool overlay, which the pattern builds on: each domain class that overlay typed whose class is a
kind of guidance (it derives from PracticeGuidance, PracticeSupplement or Pattern) is a guidance class, refining that
domain class, so every rule of the CDD tool pattern holds on it through it. Beside the class it types what a plain domain
class lacks: the document named for its folder, the ## and ### sections of that document, each named rule under them (a
bullet whose first words are a slug in bold code), and the files of its templates/ and _examples/ folders. A heading or
bullet inside a fenced block is text, not a section or a rule."""

from __future__ import annotations

import re
from pathlib import Path

from harness.graph.edge import EdgeType
from harness.graph.graph import Graph, Node, PracticeNodes
from harness.graph.location import Location
from harness.graph.pattern_overlays import GraphOverlay
from harness.graph.saved_graph import NodeIdentity

from cdd_guidance.patterns.cdd_tool.graph_overlay import ToolTyping
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

# The kind of guidance each guidance base says a class is, by the base's name.
_KINDS = {"PracticeGuidance": "practice", "PracticeSupplement": "supplement", "Pattern": "pattern"}
_HEADING = re.compile(r"^(#{2,6}) +(.+?)\s*$")
_RULE = re.compile(r"^\s*[-*] +\*\*`([\w.-]+)`\*\*")
_FENCE = "```"


class CddGuidancePatternOverlay(GraphOverlay):
    """Types the nodes the practices read as the cdd_guidance_pattern overlay's node types."""

    # The schema's owns: ends, which place a node under its owner in the explorer tree.
    direct_kinds = frozenset({"document", "sections", "rules", "templates", "examples", "refinedBy"})

    def read(self, graph: Graph) -> None:
        """Type each domain class the CDD tool overlay typed whose class is a kind of guidance, with its document, its
        sections and rules, its templates and its worked examples."""
        practice = graph.practices.loaded(CleanEngineering)
        if practice is None:
            return
        nodes = graph.practices.part_of(practice)
        typing = ToolTyping(self, graph, nodes)
        reading = GuidanceTyping(typing, graph, nodes)
        for domain_class in nodes.nodes("CddDomainClass"):
            read = typing.refined(domain_class)
            kind = reading.kind_of(read) if read is not None else ""
            if kind:
                reading.guidance_class(domain_class, read, kind)


class GuidanceTyping:
    """One read of the CDD guidance types onto the Clean Engineering part of one graph, on top of the CDD tool types."""

    def __init__(self, typing: ToolTyping, graph: Graph, nodes: PracticeNodes) -> None:
        self.typing = typing
        self.graph = graph
        self.nodes = nodes

    def kind_of(self, read: Node, seen: frozenset[int] = frozenset()) -> str:
        """practice, supplement or pattern, by the guidance base read derives from, at any depth; empty for a class
        that is no guidance."""
        for base in read.get_fact("bases") or []:
            if base in _KINDS:
                return _KINDS[base]
        for base in self.typing.edges_to("baseClass", read):
            if id(base) not in seen and (kind := self.kind_of(base, seen | {id(read)})):
                return kind
        return ""

    def guidance_class(self, domain_class: Node, read: Node, kind: str) -> None:
        """The guidance class refining domain_class, with what lies beside the file read is declared in."""
        typed = self.typing.root("CddGuidanceClass", domain_class, {"kind": kind}, name=read.name)
        folder = Path(read.source_file).parent if read.source_file else None
        root = Path(self.graph.folder) if self.graph.folder else None
        if folder is None or root is None:
            return
        document = folder / f"{folder.name}.md"
        if (root / document).is_file():
            self._document(typed, document, (root / document).read_text(encoding="utf-8").splitlines())
        for kind_of_file, node_type, under in (("templates", "CddGuidanceTemplate", "templates"), ("examples", "CddWorkedExample", "_examples")):
            held = root / folder / under
            for file in sorted(held.rglob("*"), key=lambda each: each.relative_to(held).as_posix()) if held.is_dir() else []:
                if file.is_file() and "__pycache__" not in file.parts:
                    name = file.relative_to(held).as_posix()
                    made = self._made(node_type, file.relative_to(root).as_posix(), name, Location(file.relative_to(root).as_posix(), 1, 1))
                    made.set_fact("name", name)
                    self._own(kind_of_file, typed, made)

    def _document(self, owner: Node, document: Path, lines: list[str]) -> None:
        """The document at document, of lines, under owner, with a node for each section and named rule it holds."""
        file = document.as_posix()
        typed = self._made("CddGuidanceDocument", file, document.name, Location(file, 1, max(len(lines), 1)))
        self._own("document", owner, typed)
        open_sections: list[tuple[int, Node]] = []
        fenced = False
        for number, line in enumerate(lines, 1):
            if line.lstrip().startswith(_FENCE):
                fenced = not fenced
                continue
            if fenced:
                continue
            heading = _HEADING.match(line)
            if heading:
                level, text = len(heading.group(1)), heading.group(2)
                open_sections = [(held, node) for held, node in open_sections if held < level]
                path = "/".join([*(node.name for _held, node in open_sections), text])
                section = self._made("CddGuidanceSection", f"{file}:{path}", text, Location(file, number, number))
                section.set_fact("heading", text)
                self._own("sections", open_sections[-1][1] if open_sections else typed, section)
                open_sections.append((level, section))
                continue
            rule = _RULE.match(line)
            if rule and open_sections:
                slug = rule.group(1)
                section = open_sections[-1][1]
                made = self._made("CddGuidanceRule", f"{section.node_id.split(':', 2)[2]}/{slug}", slug, Location(file, number, number))
                made.set_fact("slug", slug)
                self._own("rules", open_sections[-1][1], made)

    def _made(self, node_type: str, identity: str, name: str, location: Location) -> Node:
        """The practice's node of node_type at identity, else one made there, called name."""
        node_id = f"clean_engineering:{node_type}:{identity}"
        held = self.nodes.node(node_id)
        if held is not None:
            return held
        node = Node(self.nodes.practice, NodeIdentity(type=node_type, node_id=node_id, name=name), location)
        return self.nodes.add(node, node_id, location)

    def _own(self, kind: str, owner: Node, owned: Node) -> None:
        """owned under owner by kind, and its way back to owner, unless it is there already."""
        if any(edge.child is owned for edge in self.graph.edges.from_parent(kind, owner)):
            return
        self.typing.link(kind, owner, owned)
        self.graph.edges.record(EdgeType.from_kind("belongsTo", "relationship"), owned, owner)
