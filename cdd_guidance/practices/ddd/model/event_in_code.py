"""A domain event as the code of the aggregate that publishes it declares it: what an edit of its payload, of who publishes
it and of who reacts to it writes there, beside what an edit of any block does (*ClassInCode*, card 593fe059c14b)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.code_names import CodeNames
from cdd_guidance.practices.clean_engineering.model.type_imports import TypeImports
from cdd_guidance.practices.ddd.model.aggregate_folder_move import AggregateCode
from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateParts
from cdd_guidance.practices.ddd.model.block_in_code import BlockClassMove, BlockInCode
from cdd_guidance.practices.ddd.model.class_in_code import ClassInCode
from cdd_guidance.practices.ddd.model.payload_fields import PayloadFields
from cdd_guidance.practices.ddd.model.unmarked_class import UnmarkedClass
from harness.annotations.name import Name

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model import Property
    from cdd_guidance.practices.ddd.model.building_blocks import DomainClass
    from harness.graph.graph import Node


# How a class makes one of itself, in Python and in TypeScript.
_MAKING_ITSELF = re.compile(r"(?<![\w$.])cls\s*\(|\bnew\s+this\s*\(")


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
    """The event carrying the properties of card: a field of its class for each, declared as card declares it, and each
    other it carried until now taken off, its own fields and its methods as they were. The constructor that only stores
    each field stores these; one a person wrote more in keeps what it does, and takes and sets these (*PayloadFields*).
    An event its aggregate's code declares no class for yet is declared there (*BlockInCode*), once it carries
    something."""

    def __init__(self, event: Node, card: DomainClass) -> None:
        super().__init__(event)
        self._card = card
        # What its card said it carried until now; none when it had no card.
        self._carried: list[str] | None = None
        self._beside = None
        self._fields = None
        code = AggregateParts(self._aggregate).code_file
        unmarked = UnmarkedClass.of(event)
        if self._class is None and code and card.properties and not (unmarked is not None and unmarked.told):
            self._beside = BlockInCode(self._aggregate, code).checked()

    def carried_until_now(self, properties: list[Property]) -> None:
        """Know properties, those its card wrote before the edit, as what the event carried, so nothing else is taken off
        its class."""
        self._carried = [Name(each.name).kebab for each in properties]

    @property
    def files(self) -> list[str]:
        if self._beside is not None:
            return [self._beside.code]
        return [self._declared.source.file] if self._declared is not None else []

    @property
    def _taken(self) -> set[str]:
        """The name and the words of the type of each property it is to carry no more, or by another type."""
        if self._class is None:
            return set()
        read = self._class._written_by(self._format).span_read(self._lines_of("set_payload").text, self._declared.practice.formats.adapter_class(self._format))
        constructor = read.constructor()
        now = {Name(each.name).kebab: each.type_hint for each in self._card.properties}
        declared = [*read.properties, *read.source_facts.constructor_fields(), *(constructor.parameters if constructor is not None else [])]
        changed = [each for each in declared if now.get(Name(each.name).kebab) != each.type_hint]
        return {word for each in changed for word in re.findall(r"[\w$]+", f"{each.name} {each.type_hint or ''}")}

    def _written(self) -> None:
        if self._beside is not None:
            self._beside.declared(self._card, self._reading.place_labels(self._aggregate))
            return
        lines = self._lines_of("set_payload")
        imports = TypeImports(self._class, self._format, lines.place)
        fields = PayloadFields(self._class._written_by(self._format), self._declared.practice.formats.adapter_class(self._format), lines.text, self._carried)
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
        own = {(place.file, place.start_line + at): lines[at].strip() for at in self._fields.left_alone_in(lines)}
        made = self._made_at() if self._fields.is_given_other else {}
        return [f"{file} line {line}: {said}" for (file, line), said in sorted({**made, **own}.items())]

    def _made_at(self) -> dict[tuple[str, int], str]:
        """Each line of code that makes the event, with what it gives it, by its file and its number."""
        place, name = self._declared_now().source, re.escape(self._class.name)
        references = self._class.references
        making = re.compile(rf"(?<!class )(?<![\w$]){name}\s*\(" if place.file.endswith(".py") else rf"\bnew\s+(?:[\w$]+\.)*{name}\s*\(")
        found = {
            (file, at): said
            for file in {place.file, *(references.relative(path) for path in references.importing_files())}
            for at, said in self._lines_saying(making, file)
        }
        itself = ((at, said) for at, said in self._lines_saying(_MAKING_ITSELF, place.file) if place.start_line <= at <= place.end_line)
        return {**found, **{(place.file, at): said for at, said in itself}}

    def _lines_saying(self, pattern: re.Pattern[str], file: str) -> list[tuple[int, str]]:
        """Each line of file whose code, its comments and strings left out, pattern finds, with its number."""
        lines = [line.rstrip() for line in self._reading.graph.file_texts.of(self._root / file)]
        code = CodeNames([f"{line}\n" for line in lines], "", Path()).code.split("\n")
        return [(at, line.strip()) for at, (line, said) in enumerate(zip(lines, code), 1) if pattern.search(said)]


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
