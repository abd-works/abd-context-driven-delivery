"""Canonical BDD describe tree — parse and render a sketch. Code channels live in code_spec_model."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Mapping

from harness.graph.change_log import NodeChange
from harness.graph.model_node import ModelChildren
from harness.agent_tools import agent_tool, agent_toolset
from harness.mcp.mcp_annotations import mcp
from harness.graph.edit_write import EditWrite
from harness.graph.file_texts import FileTexts
from harness.graph.location import Location
from harness.graph.node_lines import NodeLines
from harness.graph.node_names import NodeNames
from harness.graph.persistent_node import OwnLinesNotWritten, PersistentNode, persisted
from harness.graph.graph import Graph


from cdd_guidance.practices.bdd.model.spec_files import SpecFiles
from cdd_guidance.practices.bdd.model.nodes import Context, Description, HoldsBlocks, Observation, holder_edit_written, private_probe_in_text, spec_written_in
from cdd_guidance.practices.bdd.model.spec_source import has_signature_marker, is_developed
from cdd_guidance.practices.source_code import CodeBody
from harness.guidance.practice_formats import FormatAdapter, Written
from harness.installation.data_class import language_adapter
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


@language_adapter(language="typescript")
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
    child_kinds = {"Description": {}}
    tool_details = {"new_description": "It is a top describe, a subject of its own beside those the spec describes."}

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit of a spec: its own code holds its describe tree, so takes an edit of a block it holds
        on its lines as it is made; any other format as every node's."""
        return EditWrite.OWN_LINES if format == self.lines_format else super().writes_edit_in(format, edit)

    def _nothing_to_write_in(self, format: str) -> bool:
        """Whether a spec with no place in format has nothing to write there: when format is on only for other fidelities
        (``_on_for_its_own_fidelity``), or writes none of its blocks (``spec_written_in``)."""
        return not (self._on_for_its_own_fidelity(format) and spec_written_in(format, self._graph_node))

    def __init__(self, graph: Graph | None = None) -> None:
        super().__init__("spec", 0, graph)
        self.preamble = CodeBody()
        self.written = None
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
    @persisted
    def rename(self, name: str) -> "BddModel":
        """Call this spec and its first top describe, the subject the spec describes, name, as one change: each format
        renders the spec with both renamed (``renamed_in_read``), so a realization writes its title and its describe's
        heading and code its describe's line, and the knowledge graph calls both name. A format that cannot write the
        rename refuses it before the graph changes (``PersistentNode.rename``); answer the spec."""
        top = self.first_held("descriptions")
        super().rename(name)
        if top is not None:
            NodeNames(self._graph_node.practice.reading.in_graph).call(top, name)
        return self

    @mcp
    @agent_tool
    @persisted
    def new_spec(self, new_file: str, describe: str) -> "BddModel":
        """Write a new spec file at new_file, a path from the project in a language the practice reads, such as
        ``shop/till_spec.py``, holding one top describe called describe, and take it into the knowledge graph; answer
        the spec it was asked of, and a chat the new spec. A file already there, or one the project's specs are not named
        as, is refused (*SpecFileRefused*), and so is one no spec is read from once written (*SpecNotRead*); a refused
        spec leaves no file behind."""
        self._added = SpecFiles(self).added(new_file, describe)
        return self

    @mcp
    @agent_tool
    @persisted
    def move_to(self, new_file: str) -> "BddModel":
        """Move this spec's file, the one it is named by, to new_file, a path from the project, with what it imports by a
        relative path reached from there and its realization naming it there, and have the knowledge graph read it
        there; answer the spec. A file already there, or one the project's specs are not named as, is refused
        (*SpecFileRefused*)."""
        SpecFiles(self).moved(new_file)
        return self

    def path_moved_to(self, edit: str, arguments: Mapping[str, Any]) -> str | None:
        """The path its ``move_to`` gives it: a spec its file's name names is called by its new file's name there
        (*SpecFiles*), for ``persisted`` to refuse when another spec of that name stands there already; none for a spec
        a realization names, which keeps its path. As any node's for every other edit."""
        if edit != "move_to":
            return super().path_moved_to(edit, arguments)
        if self._graph_node.name != Path(self.change_file).stem:
            return None
        return self._graph_node.path_named(Path(str(arguments["new_file"])).stem)

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> "BddModel":
        """Take this spec away: its file, with every describe in it, and the realization that draws it where markdown is
        on, off the disk, and the spec off the knowledge graph; answer the spec taken out."""
        SpecFiles(self).removed()
        return self

    @classmethod
    def moved_to_file(cls, change: NodeChange, graph: Graph, file: str) -> tuple[str, str] | None:
        """The file a move of a spec (``move_to``) put it in, and the path the graph reads it at there, as its file's name
        gives it; none for any other change, or once no spec is read from that file."""
        if change.operation != "move_to":
            return None
        new, in_graph = change.arguments["new_file"], graph.practices.of(cls.practice_class).reading.in_graph
        graph.reads.open_files([Path(in_graph.source_root) / new])
        return next(((new, node.path) for node in in_graph.nodes() if cls.loads_type(node.type) and node.source is not None and node.source.file == new), None)

    def lines_written_in(self, format: str, change: NodeChange) -> bool:
        """Write change in format, besides the spec's own file: a spec added or moved changes no other format's lines,
        and one removed takes its file of format away (``removal_replayed_in``)."""
        if change.operation in ("new_spec", "move_to"):
            return True
        if change.operation == "remove":
            return self.removal_replayed_in(self.persisted_on, change, format, None)
        if change.operation == "new_description":
            return holder_edit_written(self, format, change)
        return super().lines_written_in(format, change)

    @classmethod
    def removal_replayed_in(cls, graph: Graph, change: NodeChange, format: str, call: Any) -> bool:
        """Take away each file that wrote the removed spec in format, as change keeps them."""
        root = Path(graph.practices.named(change.practice).reading.in_graph.source_root)
        places = change.written_at
        for file in [*filter(None, [places.cards.get(format)]), *places.code.get(format, [])]:
            graph.file_texts.take_away(root / file)
        return True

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
        """Call read, this spec as its format's adapter read it, and its first describe, name: a realization's title
        names the spec, and code names it by its file, so only its describe's line changes there."""
        read.name = name
        if read.descriptions:
            read.descriptions[0].name = name

    def span_lines(self, texts: FileTexts, place: Location | None) -> NodeLines:
        """The whole spec in its file, at place, else the lines it is read from."""
        return NodeLines(self._graph_node, texts, place)

    def span_read(self, lines: list[str], adapter: type, numbered_from: int = 1) -> "BddModel":
        """The spec lines write, read by adapter, its format's (``spec_read``), lines' first numbered numbered_from."""
        return adapter().spec_read(lines, numbered_from)

    def span_render(self, read: "BddModel") -> list[str]:
        """read rendered by what read it, as a render of its whole file writes it (``block_rendered``)."""
        return read.read_in.block_rendered(read)

    def spec_read(self, lines: list[str], numbered_from: int = 1) -> "BddModel":
        """The spec lines write in markdown: a BDD realization document, read in its heading notation from its title
        (*RealizationBlocks*), lines' first numbered numbered_from."""
        return _realization_blocks().spec_read(lines, numbered_from)

    def block_read(self, lines: list[str], numbered_from: int = 1) -> Description | Context | Observation | None:
        """The block lines write in markdown, read standing alone in a realization's heading notation
        (*RealizationBlocks*): a describe or context from its heading, an `it` from its line in a fence, lines' first
        numbered numbered_from."""
        return _realization_blocks().block_read(lines, numbered_from)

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

