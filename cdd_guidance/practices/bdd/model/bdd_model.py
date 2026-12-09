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
        """The spec a BDD realization document draws, read in the heading notation the realization fidelity writes it
        in: its name from the title, its describe tree from the headings and fences under it (*RealizationBlocks*)."""
        read = _realization_blocks().spec_read(text.splitlines())
        self.name = read.name
        self.descriptions = list(read.descriptions)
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
        """canonical as a BDD realization document writes it, so a read of the render takes what was rendered: its
        title, then its describe tree in the heading notation (*RealizationBlocks*); refused for a finished spec, whose
        test bodies a tree loses."""
        canonical.refuse_losing_bodies()
        return "\n".join(_realization_blocks().block_rendered(canonical)) + "\n"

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

