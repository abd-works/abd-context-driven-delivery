"""The class a building block a tool adds to an aggregate is declared as in the code that declares the aggregate's other
classes, so the domain model never holds a block its code lacks: the tactics fidelity's format is the code (card
8cfd345b1482)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.base_class_model import Module, OoadClass
from cdd_guidance.practices.clean_engineering.model import joined_module_path
from harness.markdown.format import Format

if TYPE_CHECKING:
    from cdd_guidance.practices.ddd.model.building_blocks import DomainClass
    from harness.graph.graph import Node

# The building blocks a tool adds whose class the card writes whole, so code declares them beside the aggregate's
# classes as they are added: what a factory creates and what a specification judges are its members' types.
DECLARED_BESIDE_THE_AGGREGATE = ("Factory", "Specification")


class BlockInCode:
    """*BlockInCode* is a new building block of an aggregate as the code that declares the aggregate's classes declares
    it: its class, after the last of the classes that file declares of the aggregate, as the code's language writes a
    class, its stereotypes its decorators and the aggregate's place its doc comment."""

    def __init__(self, aggregate: Node, code: str) -> None:
        self._aggregate = aggregate
        self._code = code

    def declared(self, card: DomainClass, place: list[str]) -> None:
        """Declare card, the new block's card, as a class of the code just after the last class of the aggregate there,
        place the labels of the aggregate's contexts and its own name, and have the knowledge graph read the code
        again, as it reads a file a class was put in, so the block is joined to its class as a read of both files
        joins them."""
        last = self._last_class()
        format = Format.from_extension(Path(self._code).suffix).name
        written = OoadClass.from_graph_node(last, last.practice, self._code)._written_by(format)
        lines = written.declaration_lines(written.persisted_on.file_texts, None)
        lines.put_after(self._class_lines(card, place, last.practice.formats.adapter_class(format)))
        root = Path(self._aggregate.practice.reading.in_graph.source_root)
        document = self._aggregate.practice.reading.document_place(self._aggregate).file
        written.persisted_on.reads.refresh([str(root / self._code), str(root / document)], apart=False, checks=False)

    def _last_class(self) -> Node:
        """The class the code declares last of the aggregate's blocks, each joined to its class by `isA`."""
        index = self._aggregate.practice.reading.in_graph.edge_index
        declared = [edge.child for part in index.direct_children(self._aggregate) for edge in index.leaving(part) if edge.kind == "isA" and edge.child.source is not None and edge.child.source.file == self._code]
        return max(declared, key=lambda each: each.source.end_line)

    @staticmethod
    def _class_lines(card: DomainClass, place: list[str], adapter: type) -> list[str]:
        """card as adapter, the code's language's model, writes its class (``render_class``), in a module at place:
        the blank lines that part it from the class above first."""
        model = adapter()
        module = model.load_module(Module(joined_module_path(place), 1))
        return model.render_class(card.write_into(module, place), [], model)
