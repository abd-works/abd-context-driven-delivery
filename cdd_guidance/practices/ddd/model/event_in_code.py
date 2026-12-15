"""A domain event as the code of the aggregate that publishes it declares it: what an edit of its payload, of who publishes
it and of who reacts to it writes there, beside what an edit of any block does (*ClassInCode*, card 593fe059c14b)."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.type_imports import TypeImports
from cdd_guidance.practices.ddd.model.aggregate_folder_move import AggregateCode
from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateParts
from cdd_guidance.practices.ddd.model.block_in_code import BlockClassMove, BlockInCode
from cdd_guidance.practices.ddd.model.class_in_code import ClassInCode
from cdd_guidance.practices.ddd.model.payload_fields import PayloadFields

if TYPE_CHECKING:
    from cdd_guidance.practices.ddd.model.building_blocks import DomainClass
    from harness.graph.graph import Node


class EventUnlinkedInCode(ClassInCode):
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


class EventPayloadInCode(ClassInCode):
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


class EventMovedInCode(ClassInCode):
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
