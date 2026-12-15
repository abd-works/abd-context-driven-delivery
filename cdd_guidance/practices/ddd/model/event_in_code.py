"""A domain event as the code of the aggregate that publishes it declares it: a class of its own, which each edit of the
event writes with the document, so the domain model, the code and the knowledge graph say the same (card 593fe059c14b)."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.model.python.python_imports import PythonImports, annotations_of
from cdd_guidance.practices.clean_engineering.model.type_imports import TypeImports
from cdd_guidance.practices.ddd.model.aggregate_folder_move import AggregateCode
from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateParts, AggregateRuleBroken
from cdd_guidance.practices.ddd.model.block_in_code import BlockClassMove, BlockInCode
from cdd_guidance.practices.ddd.model.payload_fields import PayloadFields
from harness.graph.moved_in_graph import MovedInGraph

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.code_lines import CodeLines
    from cdd_guidance.practices.ddd.model.building_blocks import DomainClass
    from harness.graph.graph import Location, Node


class EventInCode:
    """*EventInCode* is event, one of the graph's, as the code of its aggregate declares it, before an edit of it: the
    class it is by (``isA``), or none. An edit of it is made of its own kind, such as *EventRenamedInCode*, checked as it
    is asked for, so one refused writes no line, and gives each file it may write (``files``), which is put back when
    the edit fails. This one, for an edit that changes no code, writes nothing."""

    def __init__(self, event: Node) -> None:
        self._event = event
        self._reading = event.practice.reading
        self._aggregate = self._reading.in_graph.edge_index.direct_parent(event)
        self._root = Path(self._reading.in_graph.source_root)
        # The class code declares the event as; none when no code does.
        self._declared = next((edge.child for edge in self._reading.in_graph.edge_index.from_parent("isA", event) if edge.child.source is not None), None)
        self._class = OoadClass.from_graph_node(self._declared, self._declared.practice) if self._declared is not None else None
        self._format = self._class.lines_format if self._class is not None else ""

    @property
    def files(self) -> list[str]:
        """Each code file the edit may write, by its path from the project."""
        return []

    def made(self) -> None:
        """Write the edit, once the document holds it, and have the graph read what it wrote again with the document,
        as a read of them all joins them."""
        if self.files:
            self._written()
            self._read_again()

    @property
    def left_alone(self) -> list[str]:
        """Each line of code the edit left as a person wrote it, for that person to look at: `order.py line 31: ...`."""
        return []

    def _written(self) -> None:
        """Write the edit in each of its files."""

    def _refused_over(self, edit: str, reading: list[str]) -> None:
        """Refuse edit while reading, files that still read its class, are not none (*AggregateRuleBroken*)."""
        if reading:
            raise AggregateRuleBroken(f"{edit} {self._event.path}", f"{', '.join(reading)} still reads its class {self._class.name}; take it out of there first")

    def _lines_of(self, edit: str) -> CodeLines:
        """The lines its class is declared on, as they are now, for edit to write."""
        return self._class._written_by(self._format).span_lines_edited(self._class.persisted_on.file_texts, None, edit)

    def _lines_at(self, place: Location) -> list[str]:
        return self._reading.graph.file_texts.of(self._root / place.file)[place.start_line - 1:place.end_line]

    def _read_again(self) -> None:
        graph, document = self._reading.graph, self._reading.document_place(self._aggregate).file
        graph.file_texts.write_held()
        graph.reads.refresh([str(self._root / file) for file in [*self.files, document]], apart=False, checks=False)


class EventRenamedInCode(EventInCode):
    """The event called name: its class, each import of it and each use an import gives it (*ClassReferences*)."""

    def __init__(self, event: Node, name: str) -> None:
        super().__init__(event)
        self._name = name
        self._files = self._checked_files() if self._class is not None else []

    def _checked_files(self) -> list[str]:
        """Each file the rename may write, each model document whose cards name the class among them, once every one of
        them can be read and the code has no class of the name already."""
        self._refused_when_taken()
        references, name = self._class.references, self._class.name
        named = references.lines_renamed(self._format, name, self._name, self._class.code_references_in(self._format))
        carding = [path for path in references.every_model_document if any(name in line for line in references.document_lines(path))]
        return [*dict.fromkeys([self._declared.source.file, *(references.relative(path) for path in (*named, *carding))])]

    def _refused_when_taken(self) -> None:
        """Refuse the rename when the code that declares the class declares another called the new name
        (*AggregateRuleBroken*)."""
        file = self._declared.source.file
        for other in self._declared.practice.reading.in_graph.nodes("OoadClass"):
            if other.name == self._name and other.source is not None and other.source.file == file:
                raise AggregateRuleBroken(f"renaming {self._event.path}", f"{file} line {other.source.start_line} declares a class called {self._name} already")

    @property
    def files(self) -> list[str]:
        return self._files

    def _written(self) -> None:
        self._class.rename(self._name)


class EventRemovedInCode(EventInCode):
    """The event taken out: its class, with its decorators and its doc comment. Refused while other code imports it, or
    makes one, since that code would no longer run (*AggregateRuleBroken*); a type that names it stays, as the document
    keeps the types that name a block taken out."""

    def __init__(self, event: Node) -> None:
        super().__init__(event)
        if self._class is not None:
            self._refused_while_read()

    @property
    def files(self) -> list[str]:
        return [self._declared.source.file] if self._declared is not None else []

    def _refused_while_read(self) -> None:
        """Refuse the removal while a line outside the class needs it, naming each such line."""
        references, file, name = self._class.references, self._declared.source.file, self._class.name
        needing = [other for path in sorted(references.importing_files()) if (other := references.relative(path)) != file]
        if _needs(self._lines_of("remove").file_without(), name, file):
            needing.append(file)
        self._refused_over("removing", needing)

    def _written(self) -> None:
        lines = self._lines_of("remove")
        MovedInGraph(self._declared.practice.reading.in_graph, self._declared.source.file).removed(self._declared.path)
        lines.taken_out_apart()


class EventUnlinkedInCode(EventInCode):
    """The event consumer, an aggregate of its document, reacts to no more. It changes no code, so it is refused while
    the code of consumer still reads the event's class, since the code would react to it and the document say it does
    not (*AggregateRuleBroken*)."""

    def __init__(self, event: Node, consumer: Node) -> None:
        super().__init__(event)
        if self._class is not None:
            self._refused_over(f"taking {consumer.path} off the consumers of", self._files_reading(consumer))

    def _files_reading(self, consumer: Node) -> list[str]:
        """The files of the code of consumer that read the event's class: each that imports it, and the file that
        declares it, where a class of consumer beside it names it."""
        references, file = self._class.references, self._declared.source.file
        classes = AggregateParts(consumer).classes
        code = AggregateCode.of(consumer)
        held = {*(each.source.file for each in classes), *(code.code_files if code is not None else [])}
        importing = {references.relative(path) for path in references.importing_files()} & held
        beside = (line for each in classes if each.source.file == file for line in self._lines_at(each.source))
        return sorted({*importing, *(file for line in beside if re.search(rf"(?<![\w$]){re.escape(self._class.name)}(?![\w$])", line))})


class EventPayloadInCode(EventInCode):
    """The event carrying the properties of card and no other: a field of its class for each, declared as card declares
    it, and every other field taken off, its methods as they were. The constructor that only stores each field stores
    these; one a person wrote more in keeps what it does, and takes and sets these (*PayloadFields*). An event its aggregate's code
    declares no class for yet is declared there (*BlockInCode*), once it carries something."""

    def __init__(self, event: Node, card: DomainClass) -> None:
        super().__init__(event)
        self._card = card
        self._beside = None
        self._fields = None
        code = AggregateParts(self._aggregate).code_file
        if self._class is None and code and card.properties:
            self._beside = BlockInCode(self._aggregate, code).checked()

    @property
    def files(self) -> list[str]:
        if self._beside is not None:
            return [self._beside.code]
        return [self._declared.source.file] if self._declared is not None else []

    def _written(self) -> None:
        if self._beside is not None:
            self._beside.declared(self._card, self._reading.place_labels(self._aggregate))
            return
        lines = self._lines_of("set_payload")
        imports = TypeImports(self._class, self._format, lines.place)
        fields = PayloadFields(self._class._written_by(self._format), self._declared.practice.formats.adapter_class(self._format), lines.text)
        self._fields = fields
        told, needed = imports.told(lines.text, fields.carrying(self._card), False)
        if lines.rendered_over(lines.text, told):
            imports.put_in(needed)

    @property
    def left_alone(self) -> list[str]:
        if self._fields is None:
            return []
        place = self._declared.source
        lines = [line.rstrip() for line in self._lines_at(place)]
        return [f"{place.file} line {place.start_line + at}: {lines[at].strip()}" for at in self._fields.left_alone_in(lines)]


class EventMovedInCode(EventInCode):
    """The event published by publisher, another aggregate of its document: its class in the code that declares the
    classes of publisher, each import of it written again (*BlockClassMove*). Refused when no code declares one, since a
    read would put the event back in the aggregate whose folder its class stayed in."""

    def __init__(self, event: Node, publisher: Node) -> None:
        super().__init__(event)
        self._move = None
        self._joined = publisher
        self._left_labels = self._reading.place_labels(self._aggregate)
        if self._declared is not None:
            file = AggregateParts(publisher).file_for_class(f"moving {event.path} to {publisher.path}", self._declared.source.file)
            self._move = BlockClassMove(self._declared, file).checked()

    @property
    def files(self) -> list[str]:
        return self._move.files if self._move is not None else []

    def _written(self) -> None:
        self._move.made(self._left_labels, self._reading.place_labels(self._joined))


def _needs(lines: list[str], name: str, file: str) -> bool:
    """Whether file, a code file of lines, needs the class called name to run: anywhere but in a type in Python, whose
    types are read as it loads unless it puts that off; where it makes one in another language."""
    if not file.endswith(".py"):
        return any(re.search(rf"(?<![\w$.]){re.escape(name)}\s*\(", line) for line in lines)
    tree = ast.parse("\n".join(lines))
    in_types = {id(node) for annotation in annotations_of(tree) for node in ast.walk(annotation)}
    read = any(isinstance(node, ast.Name) and node.id == name and id(node) not in in_types for node in ast.walk(tree))
    return read or PythonImports(lines, file).needs_as_it_loads(name)
