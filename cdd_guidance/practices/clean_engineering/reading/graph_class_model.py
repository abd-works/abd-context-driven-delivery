"""GraphClassModel. The class model a drawing of Clean Engineering files draws, read from the knowledge graph, each class
carrying the place its node gives it (``OoadClass.node_place``), which its card links to: its heading in the model
document that describes it, else the code that declares it. Nothing is matched by a class's name."""

from __future__ import annotations

import os
import re
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

<<<<<<< HEAD
from harness.graph.file_lines import text_at
=======
from harness.annotations.name import Name
>>>>>>> 0f77dee21 (wip)
from harness.guidance.link_target import HeadingTargets, LinkTarget

from cdd_guidance.practices.clean_engineering.model.base_class_model import CleanEngineeringModel, Module, OoadClass
from cdd_guidance.practices.clean_engineering.model.module_context_files import CARD_NAME
from cdd_guidance.practices.clean_engineering.reading.code_read import CARD_FACT
from cdd_guidance.practices.clean_engineering.reading.document_cards import CARD_READ_FACT
from cdd_guidance.practices.clean_engineering.model.operation import Operation, Parameter
from cdd_guidance.practices.clean_engineering.model.property import Property
from cdd_guidance.practices.source_code.code_body import CODE_LANGUAGES, CodeBody, CodeLanguage

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.clean_engineering.reading.graph_reading import GraphReading

_CLASS = "OoadClass"
# The nodes a folder is read as: a module, which has a module card, or a package.
_FOLDER_KINDS = ("Module", "Package")
_OPERATION = "Operation"
# A call code writes on a class, `Ledger.record` or `Ledger.record(entry)`: the class's name, then the member's.
_CALL_ON_CLASS = re.compile(r"^(?P<owner>[A-Za-z_]\w*)\.(?P<member>[A-Za-z_$][\w$]*)")


class GraphClassModel:
    """The class model the graph reading holds of the files a drawing is made of. One model document draws the model the
    reading holds for it (``ModelDocuments.model_of``), already read with the graph, each class tied to its node by the
    line its card starts on, the place the node keeps of it in that document. A drawing beside a model document is a
    render format the graph holds nothing of (CDR 0006). Code draws the classes the code's nodes
    hold, each with what it is for and the properties, operations and parameters their nodes hold, each operation with
    what it does and calls: the whole model the code writes, so a render of code takes it from the graph and does not
    read the code again."""

    def __init__(self, reading: GraphReading) -> None:
        self._reading = reading
        self._edges = reading.graph.edges
        self._root = Path(reading.in_graph.source_root).resolve()
        self._headings = HeadingTargets()
        # Each class node by every place it is written at, its file named as the graph names it and the line, made once.
        self._by_place: dict[tuple[str, int], Node] | None = None

    def drawn(self, paths: list[Path]) -> CleanEngineeringModel | None:
        """The class model the files at paths draw, each class and module carrying its node's place; none when the graph
        holds nothing of them."""
        files = [self._named(path) for path in paths]
        if all(PurePosixPath(file).name == CARD_NAME for file in files):
            return self._modules_drawn(files)
        document = self._reading.model_documents.model_of(files[0]) if len(files) == 1 else None
        if document is not None:
            return self._document_drawn(files[0], document)
        return self._code_drawn(files)

    def _modules_drawn(self, cards: list[str]) -> CleanEngineeringModel:
        """The modules view the module cards at cards write, each card read on its own, so every module it heads is tied
        to the folder node described in that card, by the card's place, never by the module's name; a module of a card
        no folder node is described in carries no place."""
        described = {_posix(node.get_fact(CARD_FACT)): node for kind in _FOLDER_KINDS for node in self._reading.in_graph.nodes(kind)}
        modules: list[Module] = []
        for card in cards:
            folder = described.get(card)
            place = LinkTarget(self._root / card) if folder is not None else None
            for module in self._reading.practice.model_document_format().parse(text_at(self._root / card)).modules:
                module.sequential_order = len(modules) + 1
                module.node_place = place
                module.node_path = folder.path if folder is not None else ""
                modules.append(module)
        drawn = self._reading.practice.model_document_format()
        drawn.modules = modules
        return drawn

    def _document_drawn(self, file: str, document: CleanEngineeringModel) -> CleanEngineeringModel:
        """A copy of the model the reading holds for the document at file, each class at the heading of its card there; a
        class no node is written at, nor joined to its card, stays without a place."""
        drawn = document.clone()
        joined = self._joined_to(file)
        for oclass in self._classes_of(drawn):
            node = self._node_at(file, oclass.line) or self._joined_at(joined, oclass.name)
            oclass.node_place = self._headings.at(self._root / file, oclass.line) if node is not None else None
            oclass.node_path = node.path if node is not None else ""
        return drawn

    def _joined_to(self, file: str) -> list[Node]:
        """Each class node the read joined a card of the document at file to (``CARD_READ_FACT``). A class two documents
        describe keeps its place in one alone, the nearest its code, so a drawing of the other finds its node here, not
        by the line."""
        return [node for node in self._reading.in_graph.nodes(_CLASS) if file in (node.data.get(CARD_READ_FACT) or {})]

    def _joined_at(self, joined: list[Node], card: str) -> Node | None:
        """The one of joined, the nodes of a document's cards, at the path of the card called card, as the read joined
        them: every one is of the folder the document describes, so the last part of the path tells them apart, and the
        name as it is written tells apart two whose paths agree."""
        found = [node for node in joined if Name(node.name).kebab == Name(card).kebab]
        if len(found) > 1:
            found = [node for node in found if node.name == card]
        return found[0] if len(found) == 1 else None

    def _code_drawn(self, files: list[str]) -> CleanEngineeringModel | None:
        """The classes the code files declare, each in the module of the folder that holds it; none when the graph holds
        no class declared in them."""
        nodes = [node for node in self._reading.in_graph.nodes(_CLASS) if self._holds(files, node.source.file)]
        if not nodes:
            return None
        drawn = CleanEngineeringModel(name="", sequential_order=1)
        modules: dict[str, Module] = {}
        for order, node in enumerate(nodes, start=1):
            folder = self._edges.direct_parent(node)
            name = folder.name if folder is not None else ""
            if name not in modules:
                modules[name] = Module(name=name, sequential_order=len(modules) + 1)
            modules[name].classes = [*modules[name].classes, self._class_of(node, order)]
        drawn.modules = list(modules.values())
        return drawn

    def _class_of(self, node: Node, order: int) -> OoadClass:
        """The class node holds: what it is for, its stereotypes and bases, its properties, and its operations with
        their parameters, what each does and calls, the statements of its body in the language its code is written in, and
        whether it belongs to the class rather than to an instance."""
        oclass = OoadClass(name=node.name, sequential_order=order, intent=str(_own(node, "description") or ""))
        oclass.stereotypes = list(node.get_fact("stereotypes") or [])
        oclass.bases = list(node.get_fact("bases") or [])
        oclass.properties = [self._property_of(edge.child, place) for place, edge in enumerate(self._edges.from_parent("properties", node), start=1)]
        operations = [edge.child for edge in self._edges.from_parent("owns", node) if edge.child.type == _OPERATION]
        oclass.operations = [self._operation_of(operation, place) for place, operation in enumerate(operations, start=1)]
        self._placed(oclass, node)
        return oclass

    def _placed(self, oclass: OoadClass, node: Node | None) -> None:
        """Give oclass the place and the path of node, the class node it was made from; none for no node."""
        oclass.node_place = self.place_of(node) if node is not None else None
        oclass.node_path = node.path if node is not None else ""

    def _property_of(self, node: Node, order: int) -> Property:
        drawn = Property(node.name, order, str(node.get_fact("value_type") or ""))
        drawn.description = str(_own(node, "description") or "")
        drawn.is_static = bool(_own(node, "is_static"))
        return drawn

    def _operation_of(self, node: Node, order: int) -> Operation:
        operation = Operation(node.name, order, str(node.get_fact("return_type") or ""))
        parameters = self._edges.from_parent("hasParameter", node)
        operation.parameters = [self._parameter_of(edge.child, place) for place, edge in enumerate(parameters, start=1)]
        operation.description = str(_own(node, "description") or "")
        operation.is_static = bool(_own(node, "is_static"))
        operation.callees = list(_own(node, "callees") or [])
        operation.callee_cards = self._callee_cards(node, operation.callees)
        operation.body = CodeBody(str(_own(node, "body_text") or ""), _language_of(node.source.file))
        return operation

    def _parameter_of(self, node: Node, place: int) -> Parameter:
        return Parameter(node.name, place, str(node.get_fact("type_hint") or ""), str(node.get_fact("default") or ""))

    def _callee_cards(self, node: Node, callees: list[str]) -> dict[str, LinkTarget | None]:
        """For each of callees, the calls the operation at node writes, that is made on a class the graph joined it to by
        an ``invokes`` edge, the heading of that class's card in the model document that describes it, the place the
        class's node keeps by the identity the card shares with it; none when no model document describes the class.
        A call is read against the edges the graph already joined: one whose class and member are those of an operation
        the node invokes is that call. A call the graph joined to nothing has no entry."""
        invoked = {}
        for edge in self._edges.from_parent("invokes", node):
            owner = self._edges.direct_parent(edge.child)
            if owner is not None and owner.type == _CLASS:
                invoked[(owner.name, edge.child.name)] = owner
        cards: dict[str, LinkTarget | None] = {}
        for callee in callees:
            call = _CALL_ON_CLASS.match(callee)
            owner = invoked.get((call.group("owner"), call.group("member"))) if call is not None else None
            if owner is not None:
                place = self.place_of(owner)
                cards[callee] = place if place.anchor else None
        return cards

    def place_of(self, node: Node) -> LinkTarget:
        """Where node's class is described: its heading in a model document the reading reads, else the line of the code
        it is declared on."""
        described = next((place for place in node.places.values() if self._reading.model_documents.model_of(place.file) is not None), None)
        if described is not None:
            return self._headings.at(self._root / described.file, described.line)
        return LinkTarget(self._root / node.source.file, "", node.source.start_line or 1)

    def _node_at(self, file: str, line: int | None) -> Node | None:
        """The class node written at line of file; none when no class node is."""
        if self._by_place is None:
            self._by_place = {
                (_posix(place.file), place.line): node
                for node in self._reading.in_graph.nodes(_CLASS)
                for place in node.places.values()
            }
        return self._by_place.get((file, line)) if line else None

    def _classes_of(self, model: CleanEngineeringModel) -> list[OoadClass]:
        return [oclass for module in model.modules for oclass in module.classes]

    def _holds(self, files: list[str], file: str | None) -> bool:
        """Whether file, named as the graph names it, is one of files or sits under one of them."""
        written = _posix(file)
        return bool(written) and any(written == path or written.startswith(f"{path}/") for path in files)

    def _named(self, path: Path) -> str:
        """path as the graph names a file: from its source root, with forward slashes."""
        return _posix(os.path.relpath(Path(path).resolve(), self._root))


def _language_of(file: str | None) -> CodeLanguage | None:
    """The language the code at file is written in, by its extension; none for a file no code language writes."""
    suffix = PurePosixPath(_posix(file)).suffix
    return next((language for language in CODE_LANGUAGES if suffix in language.suffixes), None)


def _own(node: Node, fact: str) -> object:
    """The fact node holds itself; none when only a node above it holds it, such as the class a member belongs to."""
    return node.facts.get(fact)


def _posix(file: str | None) -> str:
    return (file or "").replace("\\", "/")
