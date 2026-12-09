"""Canonical BDD describe tree — parse and render a sketch. Code channels live in code_spec_model."""

from __future__ import annotations

import re

from harness.graph.model_node import ModelChildren
from harness.agent_tools import agent_tool, agent_toolset
from harness.mcp.mcp_annotations import mcp
from harness.graph.file_texts import FileTexts
from harness.graph.location import Location
from harness.graph.node_lines import NodeLines
from harness.graph.persistent_node import OwnLinesNotWritten, PersistentNode
from harness.graph.graph import Graph, Node

from cdd_guidance.practices.source_code import CallGraph, parse_arrow_line
from cdd_guidance.practices.bdd.model.nodes import Context, Description, HoldsBlocks, Observation, private_probe_in_text
from cdd_guidance.practices.bdd.model.spec_source import has_signature_marker, is_developed
from cdd_guidance.practices.source_code import CodeBody
from harness.guidance.practice_formats import FormatAdapter, Written
from harness.markdown.format import ContentNotHeld


class SpecBodiesNotKept(ContentNotHeld):
    """A finished spec was asked for in a format that holds its describe tree only, a markdown tree or a sketch: its
    imports, its setup and every test body would be lost, and written back over the spec, its tests would become
    signatures."""

    def __init__(self, tests: list[str]) -> None:
        super().__init__(
            "the spec is finished, and a tree holds no test body, so these tests would come back as signatures, with the "
            f"spec's imports and setup gone: {'; '.join(tests)}. Keep the spec in its code format, or render it to another code format"
        )
        self.tests = tests


def _phrase_renamed(text: str, old: str, new: str) -> str:
    """text with the first place it writes old as a whole phrase, in any case, written with new, in lower case where
    text writes old in lower case; text as it is when it does not write old."""
    found = re.search(rf"(?<![\w$]){re.escape(old)}(?![\w$])", text, re.IGNORECASE)
    if found is None:
        return text
    written = new.lower() if found.group(0).islower() else new
    return text[:found.start()] + written + text[found.end():]


@agent_toolset
class BddModel(HoldsBlocks, PersistentNode, FormatAdapter):
    # Its node tools are a spec's, `spec.rename`.
    domain_slug = "spec"
    _semantic_type_name = "Spec"
    graph_facts = (
        "patches_infrastructure",
        "signature_marker",
        "developed",
        "top_level_describes",
        "private_probe",
        "imported_classes",
    )
    _belongs = {("Description", "Spec")}
    # A spec's code holds its describe tree, so an edit of a block it holds is written there as it is made.
    code_holds_own_lines = True

    def __init__(self, graph: Graph | None = None) -> None:
        super().__init__("spec", 0, graph)
        self.preamble = CodeBody()
        self.written = None
        # The blank lines its file was read with above each describe, by the describe's place among them.
        self.read_gaps: list[list[str]] = []
        self._descriptions = ModelChildren(self, "descriptions")

    @property
    def descriptions(self) -> list[Description]:
        return self._descriptions

    @descriptions.setter
    def descriptions(self, descriptions: list[Description]) -> None:
        self._descriptions.refill(descriptions)


    @classmethod
    def named(cls, name: str) -> "BddModel":
        """A spec called name, with no describe tree yet, as a node tool makes one to stand on the knowledge graph's."""
        spec = cls()
        spec.name = name
        return spec

    @classmethod
    def kind_written_by(cls, adapter: type) -> type[PersistentNode]:
        """The spec class adapter's format writes: the adapter itself, since each format's spec class is its adapter."""
        return adapter if issubclass(adapter, BddModel) else cls

    @mcp
    @agent_tool
    def rename(self, name: str) -> "BddModel":
        """Call this spec name: its own lines name it name in each format that writes a spec's name, as a realization's
        title does, and the knowledge graph calls it name (``PersistentNode.rename``). Then its first top describe, the
        first the spec holds on the graph, is called by the spec's new name in place of its old one where its name writes
        that, through its own node edit (*Description* ``rename``), so each format writes it at its path; answer the
        spec."""
        top = self._first_top_describe()
        old = self.name
        super().rename(name)
        if top is not None:
            renamed = _phrase_renamed(top.name, old, name)
            if renamed != top.name:
                top.rename(renamed)
        return self

    def _first_top_describe(self) -> Description | None:
        """The first describe this spec holds on the knowledge graph, as a node its tools name by the file the spec's
        were; none for a spec that holds none."""
        node = self._graph_node
        edges = node.practice.reading.in_graph.edge_index
        first: Node | None = next((child for child in edges.direct_children(node) if child.type == "Description"), None)
        if first is None:
            return None
        return first if isinstance(first, Description) else Description.from_graph_node(first, node.practice, self.change_file)

    def renamed_on_own_lines(self, lines: NodeLines, name: str) -> None:
        """Write name on lines, the spec's own lines in its file: the spec read from them by its format's adapter, named
        name there (``renamed_in_read``), and rendered again by the adapter over lines, only the lines the rename
        changed written (*NodeLines* ``rendered_over``), as a realization's title writes it; a spec whose lines write no
        name the adapter renders again is not renamed (*OwnLinesNotWritten*)."""
        read = self.span_read(lines.text, type(self))
        before = self.span_render(read)
        self.renamed_in_read(read, name)
        if not lines.rendered_over(before, self.span_render(read)):
            raise OwnLinesNotWritten(self, "rename")

    def renamed_in_read(self, read: "BddModel", name: str) -> None:
        """Call read, this spec as its format's adapter read it, name: a realization's title names the spec."""
        read.name = name

    def span_lines(self, texts: FileTexts, place: Location | None) -> NodeLines:
        """The whole spec in its file, at place, else the lines it is read from."""
        return NodeLines(self._graph_node, texts, place)

    def span_read(self, lines: list[str], adapter: type) -> "BddModel":
        """The spec lines write, read by adapter, its format's (``spec_read``)."""
        return adapter().spec_read(lines)

    def span_render(self, read: "BddModel") -> list[str]:
        """read rendered by what read it, as a render of its whole file writes it (``block_rendered``)."""
        return read.read_in.block_rendered(read)

    def spec_read(self, lines: list[str]) -> "BddModel":
        """The spec lines write in markdown: a BDD realization document, read in its heading notation from its title
        (*RealizationBlocks*)."""
        return _realization_blocks().spec_read(lines)

    def block_read(self, lines: list[str]) -> Description | Context | Observation | None:
        """The block lines write in markdown, read standing alone in a realization's heading notation
        (*RealizationBlocks*): a describe or context from its heading, an `it` from its line in a fence."""
        return _realization_blocks().block_read(lines)

    def held_blocks(self) -> list:
        """Its outermost describes, in the order its file writes them."""
        return list(self.descriptions)

    def hold_blocks(self, blocks: list) -> None:
        """Hold blocks as its outermost describes, in that order."""
        for order, block in enumerate(blocks, start=1):
            block.sequential_order = order
        self.descriptions = blocks

    def parse(self, text: str, file: str = "") -> "BddModel":
        self.descriptions = []
        _SketchReader(self).read(text)
        return self

    def add_child(self, kind: str, name: str, order: int | None = None) -> Description:
        """A new outermost describe named name, after the others unless order places it. Every block at the top of a
        spec is a description, whatever kind its file wrote it as, so kind only matches DescribeBlock.add_child."""
        description = Description(name, order or len(self.descriptions) + 1)
        self.descriptions.append(description)
        return description

    def parse_code(self, text: str) -> "BddModel":
        """Read the describe tree out of spec code; each language model knows its own syntax."""
        return self

    def load_source_facts(self, text: str) -> None:
        """Fill the facts the whole spec file owns. Its private probe is one in the lines no describe holds, since each
        describe keeps the probes in its own lines."""
        self.patches_infrastructure = bool(_PATCH_DECORATOR.search(text) or _MOCK_PATCH_IMPORT.search(text))
        self.signature_marker = has_signature_marker(text)
        self.developed = is_developed(text)
        self.top_level_describes = [description.name for description in self.descriptions]
        described = {number for description in self.descriptions for number in range(description.line, description.end_line + 1)}
        outside = "\n".join("" if number in described else line for number, line in enumerate(text.splitlines(), start=1))
        self.private_probe = private_probe_in_text(outside, 1)

    def behavior_nodes(self) -> list:
        """Every description, context, and observation under this spec, parents first."""
        found: list = []
        pending = list(self.descriptions)
        while pending:
            node = pending.pop(0)
            found.append(node)
            pending.extend(getattr(node, "contexts", []))
            pending.extend(getattr(node, "observations", []))
        return found

    def render(self, canonical: "BddModel", written: Written = Written()) -> str:
        """canonical's describe tree as indented lines; refused for a finished spec, whose test bodies a tree loses."""
        canonical.refuse_losing_bodies()
        return "\n\n".join(self._sketch_lines(item) for item in canonical.descriptions)

    def _sketch_lines(self, description: Description) -> str:
        return "\n".join([description.name, *self._children_lines(description, "")]) + "\n"

    def _children_lines(self, block: Description | Context, pad: str) -> list[str]:
        """The block's observations and contexts one level under it, in the order its file has them. Each observation
        is a fenced block when it carries a realization, else its line."""
        inner = f"{pad}  "
        lines: list[str] = []
        for child in block.children_in_order():
            if isinstance(child, Context):
                lines.extend([f"{inner}{child.name}", *self._children_lines(child, inner)])
            elif child.surface_lines or child.call_graph:
                lines.extend(self._realized_lines(child, inner))
            else:
                lines.append(f"{inner}it {child.name}")
        return lines

    def _realized_lines(self, observation: Observation, pad: str) -> list[str]:
        """The fenced block of an observation that carries a realization: its surface lines, its call graph, its name."""
        graph_lines = observation.call_graph.block().splitlines() if observation.call_graph else []
        return [
            f"{pad}```",
            *(f"{pad}-> {surface}" for surface in observation.surface_lines),
            *(f"{pad}{graph_line}" for graph_line in graph_lines),
            f"{pad}it {observation.name}",
            f"{pad}```",
        ]

    def tests_with_bodies(self) -> list[str]:
        """The name of each observation that holds a test body rather than a signature."""
        return [node.name for node in self.behavior_nodes() if isinstance(node, Observation) and not node.body.is_empty]

    def refuse_losing_bodies(self) -> None:
        """Refuse a render of this spec into a format that holds its tree only, when the spec holds test bodies."""
        tests = self.tests_with_bodies()
        if tests:
            raise SpecBodiesNotKept(tests)

    def node_at(self, path: tuple) -> BddModel | Description | Context | Observation | None:
        """The block at this path of names, the spec itself at the empty path; None when this spec has no such block."""
        found, children = self, list(self.descriptions)
        for name in path:
            found = next((child for child in children if child.name == name), None)
            if found is None:
                return None
            children = list(getattr(found, "contexts", [])) + list(getattr(found, "observations", []))
        return found


def _realization_blocks() -> "RealizationBlocks":
    """What reads and renders one block of a BDD realization document. It reads in the sketch notation, whose adapter
    is built on this module, so it is imported when a block is read, not when this module is."""
    from cdd_guidance.practices.bdd.model.realization import RealizationBlocks

    return RealizationBlocks()


_PATCH_DECORATOR = re.compile(r"^\s*@patch\s*\(", re.MULTILINE)
_MOCK_PATCH_IMPORT = re.compile(r"from unittest\.mock import patch")


class _SketchReader:
    """Reads one sketch's indented describe tree. It keeps what a read tracks from line to line: the contexts still
    open, the fenced realization being collected, and surface lines waiting for the observation below them."""

    def __init__(self, spec: BddModel) -> None:
        self.spec = spec
        self._description: Description | None = None
        self._open: list[tuple[int, Context]] = []
        self._fence: list[str] | None = None
        self._pending_surface: list[str] = []

    def read(self, text: str) -> None:
        for raw in text.splitlines():
            self._read_line(raw)

    def _read_line(self, raw: str) -> None:
        stripped = raw.strip()
        if stripped.startswith("```"):
            self._toggle_fence(raw)
            return
        if self._fence is not None:
            self._fence.append(raw)
            return
        if not stripped or stripped.startswith(("//", "#", "<!--", "Fidelity:")):
            return
        if stripped.startswith("->"):
            self._read_surface(stripped)
            return
        if stripped.startswith("it "):
            self._read_observation(stripped[3:].strip(), self._level(raw))
        else:
            self._pending_surface = []
            self._read_block(stripped, self._level(raw))

    def _toggle_fence(self, raw: str) -> None:
        if self._fence is not None:
            self._close_fence()
            return
        # An indented fence belongs to the node one level above it, so a fence one level under the description holds
        # the description's own observations. A fence at the margin belongs to the innermost open context.
        fence_level = self._level(raw)
        if fence_level:
            self._close_to(fence_level)
        self._fence = []

    def _close_fence(self) -> None:
        """Each `it` in the fence takes the call-graph lines above it as its realization, each at its depth under the
        fence's own margin, and the lines indented under it as its surface lines."""
        owner, lines, self._fence = self._owner(), self._fence or [], None
        written = [raw for raw in lines if raw.strip() and not raw.strip().startswith("//")]
        if owner is None or not written:
            return
        margin = min(self._level(raw) for raw in written)
        call_graph, observation, observed_at = CallGraph(), None, 0
        for raw in written:
            stripped, level = raw.strip(), self._level(raw) - margin
            if stripped.startswith("it "):
                observation, observed_at = owner.add_child("it", stripped[3:].strip()), level
                observation.call_graph, call_graph = call_graph, CallGraph()
            elif observation is not None and level > observed_at:
                arrow = parse_arrow_line(stripped)
                observation.surface_lines.append(arrow[1] if arrow else stripped)
            else:
                observation = None
                call_graph.add_line(stripped, level)

    def _read_surface(self, stripped: str) -> None:
        """A surface line belongs to the observation above it; before any observation it waits for the next one."""
        observation = self._current_observation()
        if observation is None:
            self._pending_surface.append(stripped[2:].strip())
            return
        arrow = parse_arrow_line(stripped)
        observation.surface_lines.append(arrow[1] if arrow else stripped)

    def _read_observation(self, name: str, level: int) -> Observation | None:
        # An `it` one level under a context belongs to it; one level under the description belongs to the description.
        self._close_to(level)
        owner = self._owner()
        if owner is None:
            return None
        observation = owner.add_child("it", name)
        observation.surface_lines, self._pending_surface = self._pending_surface, []
        return observation

    def _read_block(self, name: str, level: int) -> Description | Context | None:
        """A line at the margin opens a description; an indented line opens a context inside the nearest open block.
        Returns the block it opened, none for an indented line before any description."""
        if level == 0:
            self._description = self.spec.add_child("description", name)
            self._open = []
            return self._description
        if self._description is None:
            return None
        self._close_to(level)
        holder = self._open[-1][1] if self._open else self._description
        self._open.append((level, holder.add_child("context", name)))
        return self._open[-1][1]

    def _close_to(self, level: int) -> None:
        while self._open and self._open[-1][0] >= level:
            self._open.pop()

    def _owner(self) -> Context | Description | None:
        """The node the next observation belongs to: the innermost open context, else the description itself."""
        return self._open[-1][1] if self._open else self._description

    def _current_observation(self) -> Observation | None:
        owner = self._owner()
        if owner is None or not owner.observations:
            return None
        return owner.observations[-1]

    def _level(self, raw: str) -> int:
        """Two spaces of indent per level."""
        return (len(raw) - len(raw.lstrip(" "))) // 2
