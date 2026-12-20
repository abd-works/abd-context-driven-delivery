"""How the CDD tool pattern takes part in the graph, on the Clean Engineering practice: the Python side of each CDD tool,
typed as the pattern's schema names it (practices/clean_engineering/model/schema.yaml). A package holding a class
annotated @agent_toolset is a domain module; that class is a domain class, its @hosted_only bases that publish a tool
are shared bases, its operations published as tools are agentic operations or agentic instructions, its properties
annotated @data_field are data fields, and each operation annotated @mcp, @command or @skill publishes an MCP tool, a
command or a skill.

Each is a node of its own, placed in the schema's one hierarchy (module, class, operation, what is published), and
linked by a ``refines`` edge to the class, operation or property Clean Engineering read, whose rules its ``is:`` type
carries. Nothing is parsed here: what an annotation says comes from the facts the Clean Engineering reading keeps
(``stereotypes``, ``annotations``, ``published_as_tool``), and every join follows that reading's own edges, an
annotation's among them: each data field and operation links to the CDD annotation (``annotations``) that refines each
annotation Clean Engineering linked it to (``annotatedWith``)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from harness.annotations.name import Name
from harness.graph.edge import EdgeType
from harness.graph.graph import Graph, Node, PracticeNodes
from harness.graph.location import Location
from harness.graph.pattern_overlays import GraphOverlay
from harness.graph.saved_graph import NodeIdentity
from harness.mcp.cdd_home import CddHome

from cdd_guidance.patterns.cdd_tool.app_typing import AppTyping
from cdd_guidance.patterns.cdd_tool.generated_typing import GeneratedTyping
from cdd_guidance.patterns.cdd_tool.installer_typing import InstallerTyping
from cdd_guidance.patterns.cdd_tool.measured_calls import Measured, MeasuredCalls
from cdd_guidance.patterns.cdd_tool.story_typing import PLACES, StoryTyping
from cdd_guidance.patterns.cdd_tool.tool_files import AnnotationFiles, ToolFiles
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.reading.annotation_links import AnnotationLinks
from cdd_guidance.practices.stories.stories import Stories

if TYPE_CHECKING:
    from harness.guidance.guidance import PracticeGuidance

_TOOLSET = "Agent Toolset"
_HOSTED_ONLY = "Hosted Only"
_REFINES = "refines"
# The way back of refines, from the Clean Engineering node to the node of this overlay that types it, kept only for a
# node no node of the overlay owns (a domain module, an app, an installer): the explorer tree shows it under the node it
# types, where a person opening that package or class finds it, since the walk from the practice's root reaches nothing
# else of the overlay.
_REFINED_BY = "refinedBy"
# The kind of edge that hangs each CDD annotation straight under Clean Engineering's root, in an area of its own: no
# node owns an annotation, and the Clean Engineering annotation it refines has a place in the tree only once the module
# declaring it is read.
_CDD_ANNOTATIONS = "cddAnnotations"
_ANNOTATIONS_AREA = "CDD annotations"
# The node type the overlay types each CDD annotation as.
_CDD_ANNOTATION = "CddAnnotation"
# The language a @language_adapter names for which the installer generates the TypeScript the overlay types.
_TYPESCRIPT = "typescript"
# The class every CDD annotation derives from, by its identity, and the package CDD's annotations are declared in: an
# annotation whose class the graph does not hold, as one of harness in a read of space/session alone, is CDD's when the
# module that declares it is in that package.
_ANNOTATION_CLASS = "clean_engineering:OoadClass:harness/annotations/annotation.py:Annotation"
_CDD_PACKAGE = "harness"
# What no measure says of an operation, before any of its tools is found measured.
_UNMEASURED = Measured(0.0, "")


class CddToolOverlay(GraphOverlay):
    # The schema's owns: ends, which place a node under its owner in the explorer tree.
    direct_kinds = frozenset({"domainClasses", "baseClass", "operations", "dataFields", "publishes", _REFINED_BY, _CDD_ANNOTATIONS, "scenarios", *PLACES})

    def files_viewed(self, node: Node) -> list[Path]:
        """Of a Clean Engineering folder opened on a graph opened by names, the files its tools are declared in, then
        those of their shared bases (*ToolFiles*), so the domain module shows under it as it opens; of the CDD
        annotations area, the files declaring CDD's annotations (*AnnotationFiles*), so it lists every one as it opens."""
        if not isinstance(node.practice, CleanEngineering):
            return []
        if node.is_area:
            return AnnotationFiles(node).unread() if node.name == _ANNOTATIONS_AREA else []
        return ToolFiles(node).unread()

    def explorer_areas_of(self, practice: PracticeGuidance) -> tuple[tuple[str, str], ...]:
        """The CDD annotations, a root of their own, in an area at the top of Clean Engineering's tree."""
        return ((_ANNOTATIONS_AREA, _CDD_ANNOTATIONS),) if isinstance(practice, CleanEngineering) else ()

    def types_read_on_opening(self, practice: PracticeGuidance, area: str) -> tuple[str, ...]:
        """The CDD annotations, which the CDD annotations area reads when it is opened (``files_viewed``), so it shows at
        the top of Clean Engineering's tree before any file is read."""
        return (_CDD_ANNOTATION,) if isinstance(practice, CleanEngineering) and area == _ANNOTATIONS_AREA else ()

    def __init__(self, pattern: PracticeGuidance) -> None:
        super().__init__(pattern)
        # How long each tool was measured to take, by the working copy it is read for.
        self._measured_calls: dict[str, MeasuredCalls] = {}

    def measured_calls(self, graph: Graph) -> MeasuredCalls:
        """How long each tool of graph's working copy was measured to take, kept for the working copy so its sources are
        read again only when they change: its measured facts, and the logs of the cdd server serving this process."""
        root = str(graph.folder or ".")
        if root not in self._measured_calls:
            log = CddHome().log_path
            self.measure_with(graph, MeasuredCalls(root, (log, log.with_name(f"{log.name}.1"))))
        return self._measured_calls[root]

    def measure_with(self, graph: Graph, calls: MeasuredCalls) -> None:
        """Read how long graph's tools took from calls, such as a spec's own log, in place of the cdd server's."""
        self._measured_calls[str(graph.folder or ".")] = calls

    def read(self, graph: Graph) -> None:
        """Type the Python side of each CDD tool among the classes Clean Engineering read, then the tests of each story
        the Stories practice read (*StoryTyping*)."""
        practice = graph.practices.loaded(CleanEngineering)
        if practice is not None:
            self._read_code(graph, graph.practices.part_of(practice))
        stories = graph.practices.loaded(Stories)
        if stories is not None:
            nodes = graph.practices.part_of(stories)
            StoryTyping(ToolTyping(self, graph, nodes), graph, nodes).read()

    def _read_code(self, graph: Graph, nodes: PracticeNodes) -> None:
        """Type each class read now, and each domain class typed before, whose shared bases a refresh of another file
        may have taken away."""
        typing = ToolTyping(self, graph, nodes)
        read_now = nodes.nodes_read_now("OoadClass")
        typing.installers.read(dict.fromkeys([*read_now, *typing.held_refined("CddInstaller")]))
        for node in dict.fromkeys([*read_now, *typing.held_refined("CddDomainClass")]):
            if typing.is_domain_class(node):
                typing.domain_class(node)
        typing.link_returns()
        typing.declared_annotations(read_now)
        typing.apps.read()


class ToolTyping:
    """One read of the CDD tool types onto the Clean Engineering part of one graph."""

    def __init__(self, overlay: CddToolOverlay, graph: Graph, nodes: PracticeNodes) -> None:
        self.overlay = overlay
        self.graph = graph
        self.nodes = nodes
        self.installers = InstallerTyping(self)
        self.generated = GeneratedTyping(self)
        self.apps = AppTyping(self)
        self.measured = overlay.measured_calls(graph)
        # Each operation typed in this read, with the Clean Engineering operation it refines, whose answer is linked
        # once every domain class of the read is typed (``link_returns``).
        self._answering: dict[int, tuple[Node, Node]] = {}
        # The slowest measure of each operation typed in this read, over every tool published from it.
        self._measured: dict[int, Measured] = {}

    def held_refined(self, node_type: str) -> list[Node]:
        """The Clean Engineering node each node of node_type typed before refines, for a read of other files to type
        again; none for a node whose refined node is gone."""
        return [each for each in (self.refined(node) for node in self.nodes.nodes(node_type)) if each is not None]

    def is_domain_class(self, node: Node) -> bool:
        """Whether node is a Python class annotated bare @agent_toolset."""
        return _TOOLSET in (node.get_fact("stereotypes") or []) and node.file_language == "python"

    def typed_as(self, node_type: str, read: Node) -> Node | None:
        """The node of node_type the overlay typed read as, by read's identity; none when read is not one."""
        return self.graph.node(_id_of(node_type, read))

    def refined(self, node: Node) -> Node | None:
        """The Clean Engineering node a node of this overlay refines; none when that node is gone."""
        edges = self.graph.edges.from_parent(_REFINES, node)
        return edges[0].child if edges else None

    def domain_class(self, read: Node) -> None:
        """The domain class of read, under its domain module, with its shared bases, data fields and operations."""
        toolset = Name(read.name).kebab
        typed = self.typed("CddDomainClass", read, {
            "toolset": toolset,
            "languageAdapter": _keyword(read, "language_adapter", "language"),
            "identity": _arguments(read, "identity"),
        })
        holder = self.graph.edges.belongs_to(read)
        if holder is not None and holder.type in ("Package", "Module"):
            module = self._domain_module(holder)
            self._own("domainClasses", module, typed)
        for base in self.edges_to("baseClass", read):
            if _HOSTED_ONLY in (base.get_fact("stereotypes") or []) and any(each.get_fact("published_as_tool") for each in self.edges_to("owns", base)):
                shared = self.typed("CddSharedBase", base, {})
                self._own("baseClass", typed, shared)
                self._operations(base, shared, toolset, read)
            else:
                # The schema narrows a domain class's base classes to shared bases, so a base that is none is linked
                # as Clean Engineering read it, for the schema check to report, and placed nowhere: it keeps its own path.
                self.link("baseClass", typed, base, "relationship")
        self._data_fields(read, typed)
        self._operations(read, typed, toolset, read)
        if typed.get_fact("languageAdapter") == _TYPESCRIPT:
            self.generated.domain_class(read, typed)

    def _domain_module(self, holder: Node) -> Node:
        """The domain module of the package or module holder, named by its dotted path, with its module context."""
        relative = holder.source_file
        context = f"{relative}/.context/module-context.md"
        folder = self.graph.folder
        return self.root("CddDomainModule", holder, {
            "moduleContext": context if folder and (Path(folder) / context).is_file() else "",
        }, name=relative.replace("/", "."))

    def _data_fields(self, read: Node, typed: Node) -> None:
        for member in self.edges_to("properties", read):
            annotated = _names(member)
            if "data_field" not in annotated:
                continue
            value_type = member.get_fact("value_type") or ""
            field = self.typed("CddDataField", member, {
                "key": _keyword(member, "data_field", "key"),
                "sourceFile": "SourceFile" in value_type,
                "valueType": value_type,
            })
            self._own("dataFields", typed, field)
            self._annotations(member, field)

    def _operations(self, read: Node, typed: Node, toolset: str, domain: Node) -> None:
        """Each operation of read published as a tool, under typed, with what it publishes under toolset, the toolset of
        the domain class domain: a property published as one, such as Guidance's instructions, is an operation of the
        tool too."""
        for member in dict.fromkeys([*self.edges_to("owns", read), *self.edges_to("properties", read)]):
            if member.type not in ("Operation", "Property") or not member.get_fact("published_as_tool"):
                continue
            annotated = _names(member)
            kind = "CddAgenticInstructions" if "agent_instructions" in annotated else "CddAgenticOperation"
            facts = {"longCall": "long_call" in annotated, "waitsForNews": "waits_for_news" in annotated} if kind == "CddAgenticOperation" else {}
            operation = self.typed(kind, member, facts)
            self._own("operations", typed, operation)
            self._annotations(member, operation)
            self._answering[id(operation)] = (member, operation)
            if id(operation) not in self._measured:
                self._measure(operation, _UNMEASURED)
            self._published(member, operation, toolset, annotated, domain)

    def _annotations(self, member: Node, typed: Node) -> None:
        """Link typed to the CDD annotation of each annotation Clean Engineering linked member to (``annotatedWith``),
        in the order its decorators are written; what each use wrote, its arguments and keywords, stays in member's
        ``annotations`` fact."""
        for annotation in self.edges_to("annotatedWith", member):
            if self.is_cdd_annotation(annotation):
                self.link("annotations", typed, self.cdd_annotation(annotation))

    def cdd_annotation(self, annotation: Node) -> Node:
        """The CDD annotation refining annotation, a Clean Engineering annotation of CDD's."""
        spelled = _spelled(annotation)
        typed = self.typed(_CDD_ANNOTATION, annotation, {"spelled": spelled}, name=spelled)
        self.link(_CDD_ANNOTATIONS, self.nodes.root, typed)
        return typed

    def declared_annotations(self, classes: list[Node]) -> None:
        """Type as a CDD annotation each annotation the files of classes declare for a class of CDD's annotations
        (``AnnotationLinks.declared_as``), so every CDD annotation is there from its declaration, before any tool uses
        it: a declaration no decorator names, such as @hosted_only in a read of harness alone, showed nowhere."""
        links = AnnotationLinks(self.nodes.practice.reading)
        for cls in classes:
            if cls.file_language == "python" and self._derives_from_annotation(cls, set()):
                for annotation in links.declared_as(cls):
                    self.cdd_annotation(annotation)

    def is_cdd_annotation(self, annotation: Node) -> bool:
        """Whether annotation is CDD's: its class derives from Annotation, or, when the graph holds no class of it, the
        module that declares it is in CDD's harness."""
        classes = self.edges_to("hasType", annotation)
        if classes:
            return any(self._derives_from_annotation(each, set()) for each in classes)
        return (annotation.get_fact("identity") or "").split(".")[0] == _CDD_PACKAGE

    def _derives_from_annotation(self, cls: Node, seen: set[int]) -> bool:
        if cls.node_id == _ANNOTATION_CLASS:
            return True
        seen.add(id(cls))
        return any(self._derives_from_annotation(base, seen) for base in self.edges_to("baseClass", cls) if id(base) not in seen)

    def link_returns(self) -> None:
        """Link each operation typed in this read to what it answers, once every domain class of the read is typed: a
        shared base's operation is typed with the first class extending it, which may come before the domain class it
        answers, as StoryNode's rename answering StoryMap does."""
        for member, operation in self._answering.values():
            self._returns(member, operation)

    def _returns(self, member: Node, operation: Node) -> None:
        """The domain class operation answers, else the class Clean Engineering joined its return type to, each joined
        by the class's identity, in place of what an earlier read linked."""
        index = self.nodes.edge_index
        index.drop_edges(list(index.from_parent("returns", operation)))
        for answered in self.edges_to("returns", member):
            domain = self.nodes.node(_id_of("CddDomainClass", answered))
            self.link("returns", operation, domain if domain is not None else answered)

    def _measure(self, operation: Node, measured: Measured) -> None:
        """Keep measured on operation when it is the slowest of its tools so far (``measuredSeconds``, ``measuredBy``),
        which the rules on long calls read."""
        if id(operation) in self._measured and measured.seconds <= self._measured[id(operation)].seconds:
            return
        self._measured[id(operation)] = measured
        operation.set_fact("measuredSeconds", measured.seconds)
        operation.set_fact("measuredBy", measured.by)

    def _published(self, member: Node, operation: Node, toolset: str, annotated: list[str], domain: Node) -> None:
        """The MCP tool, command, skill and rules file the installer publishes from member, each under operation, and the installer's
        link to each, read from its side: no published node names its installer."""
        published = []
        if "mcp" in annotated:
            published.append(("CddMcpTool", f"{toolset}.{member.name}", "@mcp"))
        if "command" in annotated:
            published.append(("CddCommand", f"/{_keyword(member, 'command', 'name') or Name(member.name).kebab}", "@command"))
        if "skill" in annotated:
            published.append(("CddSkill", _keyword(member, "skill", "name") or Name(member.name).kebab, "@skill"))
        if "rules" in annotated:
            published.append(("CddRulesFile", toolset, "@rules"))
        # The installer that publishes with each annotation of member, found through the annotation's class.
        publishers = {_spelled(each): self.installers.publisher(each) for each in self.edges_to("annotatedWith", member)}
        for node_type, name, spelled in published:
            made = self.held(node_type, f"{_id_of(node_type, member)}:{toolset}", name, member)
            made.set_fact("name", name)
            if node_type == "CddMcpTool":
                measured = self.measured.slowest(f"{domain.path}/{Name(member.name).kebab}", name)
                self._measure(operation, measured or _UNMEASURED)
            self._own("publishes", operation, made)
            self.link("publishedFrom", made, operation)
            installer = publishers.get(spelled)
            if installer is not None:
                self.link("publishes", installer, made, "relationship")

    def typed(self, node_type: str, read: Node, facts: dict, name: str = "") -> Node:
        """The node of node_type refining read, at read's place in its file, holding facts."""
        typed = self.held(node_type, _id_of(node_type, read), name or read.name, read)
        for fact, value in facts.items():
            typed.set_fact(fact, value)
        self.link(_REFINES, typed, read)
        return typed

    def root(self, node_type: str, read: Node, facts: dict, name: str = "") -> Node:
        """The node of node_type refining read, as ``typed`` makes it, that no node of the overlay owns: the root of a
        hierarchy of its own, shown in the explorer tree under read, the node it types."""
        typed = self.typed(node_type, read, facts, name)
        self.link(_REFINED_BY, read, typed)
        return typed

    def held(self, node_type: str, node_id: str, name: str, read: Node) -> Node:
        """The practice's node node_id, else one made of node_type called name at read's place, which a refresh of
        read's file takes away with read."""
        held = self.nodes.node(node_id)
        if held is not None:
            return held
        source = read.source
        node = Node(self.nodes.practice, NodeIdentity(type=node_type, node_id=node_id, name=name), source)
        location = Location(source.file, source.start_line, source.end_line) if source is not None else Location()
        return self.nodes.add(node, node_id, location)

    def edges_to(self, kind: str, parent: Node) -> list[Node]:
        return [edge.child for edge in self.graph.edges.from_parent(kind, parent)]

    def _own(self, kind: str, owner: Node, owned: Node) -> None:
        """owned under owner by kind, and its way back to owner, as the schema names both ends."""
        self.link(kind, owner, owned)
        if kind in ("operations", "dataFields", "domainClasses"):
            self.link("belongsTo", owned, owner)

    def link(self, kind: str, parent: Node, child: Node, display: str = "") -> None:
        self.graph.edges.record(EdgeType.from_kind(kind, display or self.overlay.display_of(kind)), parent, child)


def _id_of(node_type: str, read: Node) -> str:
    """The id of the node of node_type refining read: read's id with its type in place of read's, so the two are
    joined by read's identity (its file, its class, its member) and never by a name."""
    practice, _, rest = read.node_id.partition(":")
    _old, _, identity = rest.partition(":")
    return f"{practice}:{node_type}:{identity}"


def _spelled(annotation: Node) -> str:
    """How code writes annotation, a Clean Engineering annotation, such as @mcp: its name in the module declaring it."""
    return f"@{(annotation.get_fact('identity') or annotation.name).rpartition('.')[2]}"


def _annotations(node: Node) -> list[dict]:
    return node.get_fact("annotations") or []


def _names(node: Node) -> list[str]:
    """The name of each annotation node is written with, in order."""
    return [each.get("name", "") for each in _annotations(node)]


def _keyword(node: Node, annotation: str, keyword: str) -> str:
    """What the keyword of annotation on node says, else its first argument for a name; empty when it says none."""
    for each in _annotations(node):
        if each.get("name") == annotation:
            given = (each.get("keywords") or {}).get(keyword, "")
            if not given and keyword == "name":
                given = next(iter(each.get("arguments") or []), "")
            return given
    return ""


def _arguments(node: Node, annotation: str) -> list[str]:
    """The arguments annotation on node is written with; none when node is not annotated with it."""
    return next((list(each.get("arguments") or []) for each in _annotations(node) if each.get("name") == annotation), [])
