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
_MARKER = re.compile(r"\{\{([\w.]+)\}\}")
_FENCE = "```"
# The member of Guidance every guidance inherits as its instructions, and the one that answers its markdown values.
_INSTRUCTIONS = "instructions"
_MARKDOWN_VALUES = "markdown_values"
# The section of the document whose rules, and its subsections' rules, the installer writes as the rules file.
_SHARED_RULES = "Shared rules"
# The base a graph rule derives from, and what its class body declares, read from the lines of the class.
_GRAPH_RULE_BASE = "PracticeGraphRule"
_DECLARED = re.compile(r"^ {4}(slug|requires_judge)\s*=\s*(.+?)\s*$")
# The folders a graph rule's examples are kept in, under a folder named by its slug: whether each fails the rule.
_EXAMPLE_SIDES = {"faulty": True, "repaired": False}
# A call of a catalogue's register in a package's __init__.py, and the names it passes.
_REGISTER = re.compile(r"^(\w+)\.register\w*\(([^)]*)\)")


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
        self._kind(typed, domain_class)
        document = folder / f"{folder.name}.md"
        read_document = None
        if (root / document).is_file():
            read_document = self._document(typed, read, document, (root / document).read_text(encoding="utf-8").splitlines())
        self._instructions(typed, domain_class, read, read_document)
        self._graph_rules(read, folder, root)
        self._catalogue(typed, read, folder, root)
        for kind_of_file, node_type, under in (("templates", "CddGuidanceTemplate", "templates"), ("examples", "CddWorkedExample", "_examples")):
            held = root / folder / under
            for file in sorted(held.rglob("*"), key=lambda each: each.relative_to(held).as_posix()) if held.is_dir() else []:
                if file.is_file() and "__pycache__" not in file.parts:
                    name = file.relative_to(held).as_posix()
                    made = self._made(node_type, file.relative_to(root).as_posix(), name, Location(file.relative_to(root).as_posix(), 1, 1))
                    made.set_fact("name", name)
                    self._own(kind_of_file, typed, made)

    def _kind(self, typed: Node, domain_class: Node) -> None:
        """The kind of guidance each base of domain_class is, refining the shared base the CDD tool overlay typed it as,
        else the class Clean Engineering read; a base that is no kind of guidance is left as it is."""
        for base in self.typing.edges_to("baseClass", domain_class):
            read_base = self.typing.refined(base) if base.type.startswith("Cdd") else base
            if read_base is not None and read_base.name in _KINDS:
                kind = self.typing.root("CddGuidanceKind", base, {"kind": _KINDS[read_base.name]}, name=read_base.name)
                self.typing.link("baseClass", typed, kind)
                self.typing.link("sharedBy", kind, typed)

    def _chain(self, read: Node) -> list[Node]:
        """read and every class it derives from, nearest first."""
        chain, pending = [], [read]
        while pending:
            each = pending.pop(0)
            if each not in chain:
                chain.append(each)
                pending.extend(self.typing.edges_to("baseClass", each))
        return chain

    def _members(self, read: Node) -> list[Node]:
        return [*self.typing.edges_to("owns", read), *self.typing.edges_to("properties", read)]

    def _inherited(self, read: Node, name: str) -> Node | None:
        """The member called name of read, else of the nearest class it derives from that declares one."""
        return next((member for cls in self._chain(read) for member in self._members(cls) if member.name == name), None)

    def _instructions(self, typed: Node, domain_class: Node, read: Node, document: Node | None) -> None:
        """The instructions typed inherits from Guidance, refining the agentic instructions the CDD tool overlay typed,
        read from document, with the MCP tool, skill and rules file the installer publishes from them for typed."""
        member = self._inherited(read, _INSTRUCTIONS)
        agentic = self.typing.typed_as("CddAgenticInstructions", member) if member is not None else None
        if agentic is None:
            return
        identity = _identity(read)
        instructions = self.typing.held("CddGuidanceInstructions", f"clean_engineering:CddGuidanceInstructions:{identity}", _INSTRUCTIONS, read)
        self.typing.link("refines", instructions, agentic)
        self._own("operations", typed, instructions)
        if document is not None:
            self.typing.link("readsFrom", instructions, document)
        toolset = domain_class.get_fact("toolset") or ""
        folder = Path(read.source_file).parent.parent.name
        names = {"CddMcpTool": ("CddPublishedInstructions", f"{toolset}_instructions"), "CddSkill": ("CddInstructionsSkill", f"{folder}-{toolset}")}
        for published in self.typing.edges_to("publishes", agentic):
            if published.type in names:
                node_type, name = names[published.type]
                self._published(instructions, node_type, identity, name, published, read)
        rules_file = self._rules_file(read)
        if rules_file is not None:
            made = self._published(instructions, "CddGuidanceRulesFile", identity, toolset, rules_file, read)
            shared = self.nodes.node(f"clean_engineering:CddGuidanceSection:{document.source_file}:{_SHARED_RULES}") if document is not None else None
            for rule in self._rules_under(shared) if shared is not None else []:
                self.typing.link("holds", made, rule)

    def _published(self, instructions: Node, node_type: str, identity: str, name: str, refined: Node, read: Node) -> Node:
        """The node of node_type the installer publishes for the guidance of identity from instructions, called name,
        refining refined, what the CDD tool overlay typed Guidance's own as publishing."""
        made = self.typing.held(node_type, f"clean_engineering:{node_type}:{identity}", name, read)
        made.set_fact("name", name)
        self.typing.link("refines", made, refined)
        if not any(edge.child is made for edge in self.graph.edges.from_parent("publishes", instructions)):
            self.typing.link("publishes", instructions, made)
            self.typing.link("publishedFrom", made, instructions)
        return made

    def _rules_file(self, read: Node) -> Node | None:
        """The rules file the CDD tool overlay typed an operation of read, or of the nearest class it derives from, as
        publishing."""
        for cls in self._chain(read):
            for member in self._members(cls):
                operation = self.typing.typed_as("CddAgenticOperation", member)
                published = self.typing.edges_to("publishes", operation) if operation is not None else []
                rules_file = next((each for each in published if each.type == "CddRulesFile"), None)
                if rules_file is not None:
                    return rules_file
        return None

    def _rules_under(self, section: Node) -> list[Node]:
        """The named rules of section and of its subsections, in the order written."""
        held = list(self.typing.edges_to("rules", section))
        for each in self.typing.edges_to("sections", section):
            held.extend(self._rules_under(each))
        return held

    def _graph_rules(self, read: Node, folder: Path, root: Path) -> None:
        """Each class of the guidance's rules/ folder that derives from PracticeGraphRule and declares a slug, as a graph rule with the slug
        and judging its class declares, linked to the named rule of that slug and owning the failing and repaired
        examples kept in a folder named by it."""
        rules_folder = f"{folder.as_posix()}/rules/"
        named = {rule.get_fact("slug"): rule for rule in self.nodes.nodes("CddGuidanceRule") if rule.source_file.startswith(folder.as_posix() + "/")}
        sides = [side for name in _EXAMPLE_SIDES for side in (root / folder).rglob(name) if side.is_dir()] if (root / folder).is_dir() else []
        for cls in self.nodes.nodes("OoadClass"):
            if not cls.source_file.startswith(rules_folder) or not self._derives_from_graph_rule(cls):
                continue
            declared = _declared(root / cls.source_file, cls.source)
            slug = declared.get("slug", "")
            if not slug:
                continue
            rule = self.typing.root("CddGraphRule", cls, {"slug": slug, "requiresJudge": declared.get("requires_judge") == "True"})
            stated = named.get(slug)
            if stated is not None:
                self.typing.link("states", rule, stated)
                self.typing.link("checkedBy", stated, rule)
            for side in sorted((each for each in sides if each.parent.name == slug), key=lambda each: each.name):
                file = side.relative_to(root).as_posix()
                example = self._made("CddRuleExample", file, f"{slug}/{side.name}", Location(file, 1, 1))
                example.set_fact("failing", _EXAMPLE_SIDES[side.name])
                self._own("examples", rule, example)

    def _derives_from_graph_rule(self, cls: Node) -> bool:
        """Whether cls derives from PracticeGraphRule, at any depth: a base such as StepRule shares what its rules do."""
        return any(_GRAPH_RULE_BASE in (each.get_fact("bases") or []) for each in self._chain(cls))

    def _catalogue(self, typed: Node, read: Node, folder: Path, root: Path) -> None:
        """The catalogue the __init__.py of the guidance's package, or of its own folder, registers read in."""
        for init in (folder.parent / "__init__.py", folder / "__init__.py"):
            if not (root / init).is_file():
                continue
            for number, line in enumerate((root / init).read_text(encoding="utf-8").splitlines(), 1):
                call = _REGISTER.match(line)
                if call and read.name in [each.strip() for each in call.group(2).split(",")]:
                    file = init.as_posix()
                    catalogue = self._made("CddGuidanceCatalogue", f"{file}:{call.group(1)}", call.group(1), Location(file, number, number))
                    catalogue.set_fact("name", call.group(1))
                    self.typing.link("registeredIn", typed, catalogue)
                    self.typing.link("registers", catalogue, typed)

    def _document(self, owner: Node, read: Node, document: Path, lines: list[str]) -> Node:
        """The document at document, of lines, under owner, with a node for each section and named rule it holds, and
        under owner each value it names by a marker."""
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
            for key in _MARKER.findall(line):
                self._markdown_value(owner, read, typed, key, number)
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
        return typed

    def _markdown_value(self, owner: Node, read: Node, document: Node, key: str, number: int) -> None:
        """The value owner's document names by the marker key, first at line number, refining the markdown_values
        member read declares or inherits."""
        identity = f"{_identity(read)}:{key}"
        if self.nodes.node(f"clean_engineering:CddMarkdownValue:{identity}") is not None:
            return
        value = self._made("CddMarkdownValue", identity, key, Location(document.source_file, number, number))
        value.set_fact("key", key)
        self._own("markdownValues", owner, value)
        self.typing.link("namedIn", value, document)
        member = self._inherited(read, _MARKDOWN_VALUES)
        if member is not None:
            self.typing.link("refines", value, member)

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


def _identity(read: Node) -> str:
    """read's identity, its file and its class, without its practice or type."""
    return read.node_id.split(":", 2)[2]


def _declared(file: Path, source: Location | None) -> dict[str, str]:
    """What the body of the class at source in file declares of slug and requires_judge, each as written (a string
    without its quotes)."""
    if source is None or not file.is_file():
        return {}
    lines = file.read_text(encoding="utf-8").splitlines()[source.start_line - 1:source.end_line]
    return {match.group(1): match.group(2).strip("\"'") for match in map(_DECLARED.match, lines) if match}
