"""Markdown channel for the CleanEngineering model.

Format (language + modules/model markdown, module-first):

    # ModuleName

    *ModuleName* is [description - what it is, its boundary, collaborators, seam, constraint].

    ## ClassName

    *ClassName* is [intent]

    - [bullet about the class]
    - **Invariant:** [rule]

Top-level `#` headings are modules; `##` headings are classes within a module.
When the text contains only `#` headings (no `##`), each `#` is treated as a
module with no named classes (description-only, e.g. a language-fidelity narrative).

Section separators (model / specification fidelity inside a `##` class block):
    ------  (6 dashes)  constructor / properties boundary
    ----    (4 dashes)  properties / operations boundary
    -       (prefix)    private operation

Relationships:
  - Property lines with ``<< composition|aggregation|association >>`` become edges.
  - Operation return types and PascalCase parameter types also become edges
    (default association). An optional stereotype on the op line applies to
    the return type (e.g. ``+ << composition >> continueToForm(): PortabilityForm``).
  - A line ``---<<runs>>--> Git`` after the operations of ``Repo`` is a dependency: what the class does to
    another class at run time, labelled by that interaction.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, List, Optional

from cdd_guidance.practices.clean_engineering.model.class_stereotypes import marks_in, without_marks
from cdd_guidance.practices.clean_engineering.model.base_class_model import (
    CleanEngineeringModel,
    Module,
    OoadClass,
)
from harness.graph.heading_node_lines import HeadingNodeLines
from harness.graph.node_lines import NodeLines
from harness.graph.persistent_node import OwnLinesNotWritten
from cdd_guidance.practices.clean_engineering.model.markdown.class_card import OPERATIONS, PROPERTIES, REPOSITORY_IN_ROOT, ClassCard, ClassCardLines, member_declared
from cdd_guidance.practices.clean_engineering.model.module_context_files import ModuleMeta, listed_terms
from cdd_guidance.practices.clean_engineering.model.markdown.module_card_lines import ModuleCardLines, ModuleFactNotWritable
from cdd_guidance.practices.source_code import split_top_level
from harness.guidance.practice_formats import Written
from harness.markdown.markdown import heading_anchor

if TYPE_CHECKING:
    from harness.graph.graph import Graph
    from harness.graph.file_texts import FileTexts
    from harness.graph.location import Location
    from harness.guidance.link_target import LinkTarget
    from cdd_guidance.practices.clean_engineering.model.operation import Operation
    from cdd_guidance.practices.clean_engineering.model.property import Property


_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
# A class card's heading: the class's name in bold (`### **Cart** <<Aggregate Root>>`), as Clean Engineering's template
# writes it, or plain and followed by its stereotypes (`#### Cart <<Aggregate Root>>`), as the DDD model template that
# extends it writes it.
_CARD_HEADING = re.compile(r"^(#{2,6})\s+(?:\*\*[^*]+\*\*|[A-Za-z_]\w*\s*<<)")
# A heading a class may be written under, in a card document or a plain model document: `## ChangeLog`.
_CLASS_HEADING = re.compile(r"^#{2,6}\s+\S")
_FENCE = re.compile(r"^\s*(```|~~~)")
# A class's name in a heading with the file that declares it in brackets after it, with a word before the file or none:
# `ClassCard (markdown/class_card.py)`, `ThinSlice (new, stories/thin_slice.py)`.
_NAME_AND_FILE = re.compile(r"^(?P<name>[A-Za-z_]\w*)\s+\((?P<file>(?:\w+,\s*)?[\w./\\-]+\.\w+)\)$")
# A call code writes on a class in its words, `Ledger.record` or `Ledger.record(entry)`: the class, then the rest.
_CALL_ON_CLASS = re.compile(r"^(?P<owner>[A-Za-z_]\w*)\.(?P<rest>[A-Za-z_].*)$")
# An HTML comment written after a heading's words, as a template marks the fidelities that write the heading
# (`## {ClassName}   <!-- Md -->`): no part of what the heading names.
_HEADING_COMMENT = re.compile(r"\s*<!--.*?-->\s*$")


def _heading_words(heading: str) -> str:
    """A heading's words, without the comment written after them."""
    return _HEADING_COMMENT.sub("", heading).strip()


@dataclass
class ClassHeading:
    """A class heading as written: `Cart <<Aggregate Root>> : Basket, Auditable`, or a card's
    `**Cart** <<Entity>> — *Access Selfcare*`.

    The name comes first, then the class's stereotypes as `<<Mark>>`s, then its base classes after ` : `. A card may
    end with a note, which is kept as written so a card the model did not change reads the same. A card names its class
    in bold unless it was read from a heading that named it plainly. The file that declares the class, written in
    brackets after its name, is no part of the name: read as one, `ClassCard (markdown/class_card.py)` was a class of
    its own beside the code's `ClassCard` (card e8ba6f4fecb3, from 3d9b1ed796bd)."""

    name: str
    stereotypes: List[str] = field(default_factory=list)
    bases: List[str] = field(default_factory=list)
    note: str = ""
    bold: bool = True
    file: str = ""

    @classmethod
    def read(cls, raw: str) -> "ClassHeading":
        text = _heading_words(raw)
        bold = re.match(r"^\*\*([^*]+)\*\*", text)
        if bold is None:
            # A person may write the colon straight after the name, `BranchLedger: Ledger`.
            words = re.sub(r"^([\w$]+):\s+", r"\1 : ", without_marks(text.replace("**", "")))
            name, _, bases = words.partition(" : ")
            return cls(name.strip(), marks_in(text), bold=False).with_bases(bases)._file_apart()
        rest = without_marks(text[bold.end():])
        bases, note = (rest[1:], "") if rest.startswith(":") else ("", rest)
        if " — " in bases:
            bases, note = bases.split(" — ", 1)[0], "— " + bases.split(" — ", 1)[1]
        return cls(bold.group(1).strip(), marks_in(text[bold.end():]), note=note.strip()).with_bases(bases)

    def with_bases(self, written: str) -> "ClassHeading":
        """Take the base classes written after ` : `, separated by top-level commas."""
        self.bases = [base.strip() for base in split_top_level(written) if base.strip()]
        return self

    def _file_apart(self) -> "ClassHeading":
        """This heading with the file written in brackets after its name kept apart from it."""
        found = _NAME_AND_FILE.match(self.name)
        if found is not None:
            self.name, self.file = found["name"], found["file"]
        return self

    def text(self) -> str:
        return f"{self.name}{self._tail()}"

    def card_text(self) -> str:
        note = f" {self.note}" if self.note else ""
        name = f"**{self.name}**" if self.bold else self.name
        return f"{name}{self._tail()}{note}"

    def _tail(self) -> str:
        file = f" ({self.file})" if self.file else ""
        marks = file + "".join(f" <<{item}>>" for item in self.stereotypes)
        bases = f" : {', '.join(self.bases)}" if self.bases else ""
        return f"{marks}{bases}"


class MarkdownOoadClass(OoadClass):

    # Its own lines in a class model document are its card, whose description is every line its read takes as one.
    span_is_card = True
    heading_lines_class = ClassCardLines
    graph_facts = (*OoadClass.graph_facts, "members_above_divider")

    def __init__(self, name: str, sequential_order: int, intent: str = "") -> None:
        super().__init__(name, sequential_order, intent)
        # The member lines its card writes above ``------`` that are not its constructor, which no format reads as
        # members and write-members-under-the-divider reports.
        self.members_above_divider: List[str] = []
        # The card this class was read from, its heading, and the class as it read then.
        self._card: Optional[str] = None
        self._card_heading = ClassHeading(name)
        self._card_model = ""
        # Whether its card writes a constructor line: a card read without one, as a DDD model's, writes none.
        self._writes_constructor = True
        # Whether its card writes the operations' rule with no operation under it: a card read writes it only when it
        # wrote it, so a card given its first property writes no rule for operations it has none of.
        self._divides_no_operations = True
        # Whether its card was read with the ``------`` that opens its members, which a card of none may write.
        self._divides_no_members = False
        # Whether the notes and calls under a member are written in the order its card wrote them, as an edit of the card
        # keeps them, rather than notes first.
        self._keeps_order = False
        # Whether its card is a `**Name** «Repository»` block inside its root's card rather than under its own heading.
        self._in_root = False
        # The level of the heading its card was read under, which a card rendered again keeps.
        self.card_level = 2

    def render(self, known_names: Optional[List[str]] = None) -> str:
        lines: List[str] = [f"## {self.heading(known_names or []).text()}", ""]
        if self.intent:
            lines.extend([self.intent, ""])
        if self.properties or self.operations or self.dependencies or self._divides_no_members:
            lines.extend(ClassCard([], writes_constructor=self._writes_constructor, divides_no_operations=self._divides_no_operations, keeps_order=self._keeps_order).lines_of(self))
        lines.append("")
        return "\n".join(lines)

    def renamed_on_own_lines(self, lines: NodeLines, name: str) -> None:
        """Write name as the class's name on its card: the card rendered again under name by the markdown format's
        adapter over its own lines (``PersistentNode._span_rendered``), its marks, bases, note and every other line as
        they were: at the card's place lines are at, as a class its code declares is given them, else its own place. A
        class written in a block inside its root's card has no card of its own to render, and is not renamed
        (*OwnLinesNotWritten*)."""
        if self._in_root or not self._span_rendered("markdown", lines.place or self._own_place, "rename", {"name": name}):
            raise OwnLinesNotWritten(self, "rename")

    def member_of(self, declaration: str) -> "Property | Operation":
        """The member declaration writes as a member line of a class card (``member_declared``)."""
        return member_declared(declaration)

    def span_lines(self, texts: FileTexts, place: Optional[Location]) -> Optional[HeadingNodeLines]:
        """Its card in the markdown file: its heading and the lines under it up to the next heading, at place, else
        where it is read from; none for a class written in a block inside its root's card."""
        return None if self._in_root else HeadingNodeLines(self._graph_node, texts, place)

    def span_read(self, lines: List[str], adapter: type) -> Optional["MarkdownOoadClass"]:
        """The class its card, lines, writes, read as the markdown format reads a class under its heading
        (``read_card``), keeping the heading as it is written, in bold or plain; none when its first line is no
        heading that names this class, such as a plain section of the document."""
        if not _CLASS_HEADING.match(lines[0]):
            return None
        heading = ClassHeading.read(lines[0].lstrip("#"))
        if heading.name != self.name:
            return None
        read = type(self).read_card(heading, "\n".join(lines[1:]), 1)
        read._card_heading = heading
        read._keeps_order = True
        read._divides_no_members = any(line.strip() == PROPERTIES for line in lines)
        read.card_level = len(lines[0]) - len(lines[0].lstrip("#"))
        # A card renders a constructor line only when it was written with one, as a card read whole keeps it.
        read._writes_constructor = any(read.is_constructor(operation) for operation in read.operations)
        return read

    def member_put_on(self, member: "Property | Operation") -> None:
        """Add member to this class; a constructor is written on the card's constructor line, which the card then has."""
        super().member_put_on(member)
        self._writes_constructor = self._writes_constructor or any(self.is_constructor(each) for each in self.operations)

    def span_render(self, read: "MarkdownOoadClass") -> List[str]:
        """read's card as the markdown format writes it from the model (``card_rendered``), at the level it was read, up
        to its last written line: the blank lines that part it from the next heading are the document's, so a member
        added last is written above them."""
        return read.card_rendered(read.card_level).rstrip().splitlines()

    def heading(self, known_names: List[str]) -> ClassHeading:
        """The class's heading: its stereotypes, then the bases its declaration names."""
        written = self._card_heading
        return ClassHeading(self.name, list(self.stereotypes), self.declared_bases(known_names), written.note, written.bold, written.file)

    def keep_card(self, card: str, heading: ClassHeading) -> None:
        """Remember the card this class was read from, so an unchanged class writes it back as is, and a changed one
        writes its heading as the card did, with a constructor line only when the card wrote one."""
        self._card = card
        self._card_heading = heading
        self._writes_constructor = any(self.is_constructor(operation) for operation in self.operations)
        self._card_model = self.render()

    @property
    def has_own_heading(self) -> bool:
        """Whether the class's card sits under a heading of its own, which a link can open, rather than in a block
        inside its root's card."""
        return not self._in_root

    def keep_in_root(self, block: str) -> None:
        """Remember the `**Name** «Repository»` block inside its root's card that this class was read from."""
        self._in_root = True
        self.keep_card(block, ClassHeading(self.name, list(self.stereotypes)))

    def render_card(self, level: int) -> str:
        """The card as it was read while the class is unchanged; otherwise the card written from the model: a block
        inside its root's card when it was read as one, else under its heading."""
        if self._card is not None and self.render() == self._card_model:
            return self._card
        return self.card_rendered(level)

    def card_rendered(self, level: int) -> str:
        """The card written from the model, whatever card it was read from: a block inside its root's card when it was
        read as one, else under its heading at level."""
        body = self.render().split("\n", 1)[1]
        if self._in_root:
            return f"**{self.name}** «Repository»\n{body}\n"
        return f"{'#' * level} {self.heading([]).card_text()}\n{body}\n"

    def card_beside(self, sibling_heading: str) -> List[str]:
        """Its card's lines as a new card just after the card headed sibling_heading writes it: at that heading's level,
        naming the class in bold only when that heading does, so the cards of one document read alike."""
        heading = sibling_heading.strip()
        self._card_heading = ClassHeading(self.name, bold="**" in heading)
        return self.render_card(len(heading) - len(heading.lstrip("#"))).splitlines()

    @classmethod
    def read_card(cls, heading: ClassHeading, body: str, sequential_order: int) -> "MarkdownOoadClass":
        """The class a card shows: named and marked by its heading, filled from its body."""
        loaded = cls(name=heading.name, sequential_order=sequential_order)
        loaded.stereotypes = list(heading.stereotypes)
        loaded.bases = list(heading.bases)
        loaded._card_heading.file = heading.file
        loaded.read_body(body)
        return loaded

    def read_body(self, body: str) -> None:
        """Read this class's card body in the class-card notation: its intent, its constructor, its properties and
        operations, and the dependencies it names."""
        lines = body.splitlines()
        ClassCard(lines).read_into(self)
        self._divides_no_operations = any(line.strip() == OPERATIONS for line in lines)


class MarkdownModule(Module):
    """A module as a markdown model document writes it: its heading, the prose and bullets that describe it, and its
    class cards. Read from a card document, it keeps its own lines and each card where it stood, so it writes itself
    back as it was read."""

    class_type = MarkdownOoadClass

    _META_HEADINGS = frozenset({"seam", "dependencies", "modules fidelity", "purpose", "constraint"})

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        # Its heading line, its own lines in place, and each class card where it stood, as a card document wrote them;
        # none for a module no card document held.
        self._card_parts: Optional[list] = None
        self._card_name = ""
        # The text a plain document wrote it as, and the module as the model wrote it when that text was read; none
        # for a module no plain document held.
        self._read_text: Optional[str] = None
        self._read_as = ""
        # Each fact of the module as its own card said it when it was read alone, which an edit is compared with.
        self._card_read: dict = {}

    def start_card(self, heading: str) -> None:
        """Begin the module as a card document writes it, under its heading line."""
        self._card_name = self.name
        self._card_parts = [heading]

    def add_line(self, line: str) -> None:
        """Keep a line the card document wrote in this module, where it stood."""
        self._card_parts.append(line)

    def add_card(self, card: str) -> None:
        """Read a class card the card document wrote in this module, and keep it where it stood; a repository written
        inside it as a `**Name** «Repository»` block is a class of its own, kept where it stood in the card."""
        starts = [found.start() for found in REPOSITORY_IN_ROOT.finditer(card)]
        own = card[: starts[0]] if starts else card
        class_heading = ClassHeading.read(own.split("\n", 1)[0].lstrip("#"))
        body = own.split("\n", 1)[1] if "\n" in own else ""
        loaded = MarkdownOoadClass.read_card(class_heading, body, len(self.classes) + 1)
        loaded.keep_card(own, class_heading)
        self._add_class(loaded)
        for start, end in zip(starts, [*starts[1:], len(card)]):
            self._add_repository(card[start:end])

    def _add_repository(self, block: str) -> None:
        """A repository written as a `**Name** «Repository»` block inside its root's card, as a class of its own."""
        opening, _, body = block.partition("\n")
        name = REPOSITORY_IN_ROOT.match(opening).group(1)
        repository = MarkdownOoadClass.read_card(ClassHeading(name, ["Repository"]), body, len(self.classes) + 1)
        repository.keep_in_root(block)
        self._add_class(repository)

    def _add_class(self, loaded: MarkdownOoadClass) -> None:
        self.classes.append(loaded)
        self._card_parts.append(loaded)

    def read_body(self, body: str) -> None:
        """Read the text under the module's `#` heading: its description and bullets, then a `##` card per class."""
        split = re.split(r"(?m)^(?=##\s)", body, maxsplit=1)
        self.take_preamble(split[0].strip())
        class_order = 1
        for class_block in self._class_blocks(split[1] if len(split) > 1 else ""):
            heading = re.match(r"^#{2,3}\s+(.+)", class_block)
            class_heading = ClassHeading.read(heading.group(1)) if heading else None
            if class_heading is None or not class_heading.name or class_heading.name.lower().startswith("module "):
                continue
            self.classes.append(MarkdownOoadClass.read_card(class_heading, class_block[heading.end():].lstrip("\n"), class_order))
            class_order += 1

    def keep_text(self, text: str) -> None:
        """Remember the text a plain document wrote this module as, so an unchanged module writes it back as it was:
        the model holds a card's facts, not every word of it."""
        self._read_text = text
        self._read_as = self._from_model()

    def span_lines(self, texts: FileTexts, place: Optional[Location]) -> Optional[NodeLines]:
        """Its module card, every line of it, at place, the card its node is written in."""
        return NodeLines(self._graph_node, texts, place) if place is not None else None

    def span_read(self, lines: List[str], adapter: type) -> Optional["MarkdownModule"]:
        """The module its card, lines, writes, read as a plain model document reads a module under its `#` heading;
        none when the card opens with no such heading."""
        heading = re.match(r"^#[ \t]+(.*)", lines[0]) if lines else None
        if heading is None:
            return None
        read = type(self)(name=without_marks(_heading_words(heading.group(1))), sequential_order=1)
        read.stereotypes = marks_in(_heading_words(heading.group(1)))
        text = "\n".join(lines)
        read.read_body(text[len(lines[0]):].lstrip("\n"))
        read.keep_text(text)
        # On its card a module's language is the lines that open it alone, since the prose below its bullets, which the
        # model holds with them, stands apart.
        if read.language:
            read.language = ModuleCardLines(lines).language
        read._card_read = read._card_facts()
        return read

    def span_render(self, read: "MarkdownModule") -> List[str]:
        """read's card as it was read, with each of its facts the model changed since written in its own place, so every line the model does not hold stays as the person wrote it."""
        return read.card_kept()

    def card_kept(self) -> List[str]:
        """The card's lines as read, with each fact the model changed since written in its place there
        (*ModuleCardLines*). A fact the card would then read otherwise is refused (*ModuleFactNotWritable*)."""
        card = ModuleCardLines((self._read_text or "").rstrip("\n").split("\n"))
        was = self._card_read
        # The fact the edit changed, which a refusal names: the edit may change others of the card with it.
        edited = next((fact for fact, held in self._card_facts().items() if held != was[fact]), "name")
        if self.name != was["name"]:
            card.rename(was["name"], self.name)
        if self.stereotypes != was["stereotypes"]:
            card.write_stereotypes(self.stereotypes)
        if self.language != was["language"]:
            card.write_language(self.language)
        if self.description != was["description"]:
            card.write_purpose(self.description)
            # A card that wrote its purpose as its opening lines keeps them as its language beside the bullet.
            self.language = self.language or card.language
        if self.seam != was["seam"]:
            card.write_seam(self.seam)
            self.seam_terms = listed_terms(self.seam)
        elif self.seam_terms != was["seam_terms"]:
            self.seam = ", ".join(self.seam_terms)
            card.write_seam(self.seam)
        if self.dependencies != was["dependencies"]:
            card.write_dependencies(self.dependencies)
        if self.constraint != was["constraint"]:
            card.write_constraint(self.constraint)
        self._refused_if_read_otherwise(card, edited)
        return card.lines

    def _card_facts(self) -> dict:
        """Each fact of the module its card says, as the module now holds it."""
        return {
            "name": self.name,
            "description": self.description,
            "language": self.language,
            "seam": self.seam,
            "seam_terms": list(self.seam_terms),
            "dependencies": list(self.dependencies),
            "constraint": self.constraint,
            "stereotypes": list(self.stereotypes),
        }

    def _refused_if_read_otherwise(self, card: ModuleCardLines, edited: str) -> None:
        """Refuse card, naming the fact edited, when a read of it does not give a fact as the module holds it. A
        dependency may say more than the module it names, commas among it, so the dependencies are compared as a card
        lists them."""
        held, read = self._card_facts(), self.span_read(card.lines, type(self))._card_facts()
        held["dependencies"] = listed_terms(", ".join(self.dependencies))
        for fact in held:
            if held[fact] != read[fact]:
                raise ModuleFactNotWritable(self.name, edited, fact, held[fact], read[fact], card.has_purpose)

    def take_preamble(self, text: str) -> None:
        """The module's description, seam terms, and dependencies, from the prose and bullets under its heading."""
        if not text:
            return
        meta = ModuleMeta(text)
        self.description = meta.purpose or meta.leftover
        self.language = meta.language
        self.seam_terms = meta.seam_terms
        self.dependencies = meta.dependencies
        self.seam = self.seam or meta.seam
        self.constraint = meta.constraint

    def render(self) -> str:
        """The module as its document wrote it while the model has not changed it; otherwise written from the model."""
        written = self._from_model()
        return self._read_text if self._read_text is not None and written == self._read_as else written

    def _from_model(self) -> str:
        bullets = self._modules_fidelity_lines()
        opening = (self.language if bullets else self.description).strip()
        lines: List[str] = [f"# {self.name}" + "".join(f" <<{each}>>" for each in self.stereotypes), ""]
        if opening:
            lines.extend([opening, ""])
        lines.extend(bullets)
        if self.constraint:
            lines.extend(["## Constraint", "", self.constraint, ""])
        known = [loaded.name for loaded in self.classes]
        for loaded in self.classes:
            lines.append(loaded.render(known_names=known))
        return "\n".join(lines)

    def _modules_fidelity_lines(self) -> List[str]:
        """The Purpose, Seam, and Dependencies bullets, for a module with no class members, or with seam terms and no
        classes."""
        terms = self.public_terms()
        modules_only = bool(self.dependencies or self.seam_terms) and not any(
            loaded.properties or loaded.operations for loaded in self.classes
        )
        if not (modules_only or (terms and not self.classes)):
            return []
        lines: List[str] = []
        if self.description:
            lines.append(f"- **Purpose:** {self.description.splitlines()[0].strip()}")
        if terms:
            lines.append(f"- **Seam (terms):** {', '.join(terms)}")
        if self.dependencies:
            lines.append(f"- **Dependencies (one-way):** {', '.join(self.dependencies)}")
        elif modules_only:
            lines.append("- **Dependencies (one-way):** *(none)*")
        lines.append("")
        return lines

    def render_cards(self, module_level: int, card_level: int) -> str:
        """The module as it was read: its own text in place, each class card where it stood,
        and a class the document did not have after the last card."""
        written = []
        out: List[str] = []
        for part in self._parts_to_write(module_level):
            if isinstance(part, str):
                out.append(part)
            elif any(loaded is part for loaded in self.classes):
                out.append(part.render_card(card_level))
                written.append(part)
        for loaded in self.classes:
            if not any(loaded is done for done in written):
                out.append(loaded.render_card(card_level))
        return "".join(out)

    def _parts_to_write(self, module_level: int) -> list:
        """The heading, lines, and cards as the card document held them, under the module's current name; a heading
        and the description for a module no card document held; a module renamed since the document was read is written
        with its own heading."""
        heading = f"{'#' * module_level} {self.name}\n"
        if self._card_parts is None:
            parts = [heading, "\n"]
            if self.description:
                parts.extend([self.description.rstrip("\n") + "\n", "\n"])
            return parts
        if self.name != self._card_name:
            return [heading, *self._card_parts[1:]]
        return self._card_parts

    def _class_blocks(self, classes_text: str) -> List[str]:
        """Each `##` class card under the module, or each `###` card a `##` group holds. A `##` heading that names a
        part of the module itself, such as its seam, describes the module."""
        blocks: List[str] = []
        for class_block in re.split(r"(?m)^(?=##\s)", classes_text):
            class_block = class_block.strip()
            heading = re.match(r"^##\s+(.+)", class_block) if class_block else None
            if heading is None:
                continue
            class_name = _heading_words(heading.group(1))
            if class_name.lower() in self._META_HEADINGS:
                self._take_section(class_name.lower(), class_block[heading.end():])
            elif re.search(r"(?m)^###\s+\*\*", class_block):
                blocks.extend(nested.strip() for nested in re.split(r"(?m)^(?=###\s)", class_block) if nested.strip().startswith("###"))
            else:
                blocks.append(class_block)
        return blocks

    def _take_section(self, key: str, body: str) -> None:
        """A `##` section that describes the module: its modules-fidelity bullets, its seam, its dependencies, or its
        purpose."""
        takers = {
            "modules fidelity": self._take_fidelity_bullets,
            "seam": self._take_seam,
            "dependencies": self._take_dependencies,
            "purpose": self._take_purpose,
            "constraint": self._take_constraint,
        }
        takers[key](body)

    def _take_constraint(self, body: str) -> None:
        self.constraint = body.strip()

    def _take_purpose(self, body: str) -> None:
        self.description = body.strip()

    def _take_seam(self, body: str) -> None:
        """A narrative seam section is kept as the seam's prose; its backticked names are its terms."""
        self.seam = body.strip()
        if not self.seam_terms:
            self.seam_terms = [term for term in re.findall(r"`([^`]+)`", body) if term.strip() and "." not in term]

    def _take_dependencies(self, body: str) -> None:
        """A "**Formal (modules):** a, b" line names them; else the section's first line lists them."""
        formal = re.search(r"\*\*Formal\s*\(modules\):\*\*\s*(.+)", body, re.IGNORECASE)
        first = next((line.strip() for line in body.splitlines() if line.strip()), "")
        self.dependencies = listed_terms(formal.group(1) if formal else first)

    def _take_fidelity_bullets(self, body: str) -> None:
        meta = ModuleMeta(body)
        if meta.purpose and not self.description:
            self.description = meta.purpose
        if meta.seam_terms:
            self.seam_terms = meta.seam_terms
            self.seam = self.seam or meta.seam
        if meta.dependencies:
            self.dependencies = meta.dependencies


class CardDocument:
    """A model document of class cards under modules and resource groups, each one level deeper (`#` title, `##`
    module, `###` group, `####` card), as it was read: its lines in place, with each module where it stood, so the
    model writes it back as it was. A card's heading names its class in bold, or plainly with its stereotypes as the
    DDD model template writes it; a module is a heading at the module level with a card under it."""

    def __init__(self, model: "MarkdownCleanEngineeringModel", card_level: int) -> None:
        self._model = model
        self._card_level = card_level
        self._module_level = card_level - 2
        self._parts: list = []
        # The document's lines, the level of each heading by its line, and the module headings with a card under them.
        self._lines: List[str] = []
        self._heading_at: dict = {}
        self._starts: set = set()
        # The module and the card the reading is in.
        self._module: Optional[MarkdownModule] = None
        self._card: List[str] = []

    def read(self, text: str, headings: List[tuple]) -> None:
        """Read the document's modules and cards; every other line stays where it was written."""
        self._lines = text.splitlines(keepends=True)
        self._heading_at = {index: level for index, level, _raw in headings}
        self._starts = self._module_starts(headings)
        for index, line in enumerate(self._lines):
            self._take(index, line)
        self._close()

    def _take(self, index: int, line: str) -> None:
        level = self._heading_at.get(index)
        if level is not None and level <= self._module_level:
            self._close()
            self._module = self._module_at(index) if index in self._starts else None
            if self._module is None:
                self._parts.append(line)
        elif level is not None and self._module is not None and level <= self._card_level:
            self._close()
            self._open_card(level, line)
        else:
            self._keep(line)

    def _open_card(self, level: int, line: str) -> None:
        """A heading inside a module: a bold card at the card level opens a card; any other stays in the module."""
        if level == self._card_level and _CARD_HEADING.match(line):
            self._card.append(line)
        else:
            self._module.add_line(line)

    def _keep(self, line: str) -> None:
        """A line that is no heading: part of the card the reading is in, else of its module, else of the document."""
        if self._card:
            self._card.append(line)
        else:
            (self._module.add_line if self._module is not None else self._parts.append)(line)

    def render(self) -> str:
        """The document as it was read, each module written in place, then any module it did not have."""
        out: List[str] = []
        written = []
        for part in self._parts:
            if isinstance(part, str):
                out.append(part)
            elif any(module is part for module in self._model.modules):
                out.append(part.render_cards(self._module_level, self._card_level))
                written.append(part)
        for module in self._model.modules:
            if not any(module is done for done in written):
                out.append(module.render_cards(self._module_level, self._card_level))
        return "".join(out)

    def _module_at(self, index: int) -> MarkdownModule:
        """The module whose heading is the line at index, with the preamble under its heading."""
        heading = self._lines[index]
        module = MarkdownModule(name=_heading_words(_HEADING.match(heading).group(2)), sequential_order=len(self._model.modules) + 1)
        module.start_card(heading)
        self._model.modules.append(module)
        self._parts.append(module)
        end = next((later for later in sorted(self._heading_at) if later > index), len(self._lines))
        module.take_preamble("".join(self._lines[index + 1:end]).strip())
        return module

    def _close(self) -> None:
        """End the card the reading is in, giving it to its module."""
        if self._card and self._module is not None:
            self._module.add_card("".join(self._card))
        self._card = []

    def _module_starts(self, headings: List[tuple]) -> set:
        starts = set()
        current = None
        for index, level, raw in headings:
            if level <= self._module_level:
                current = index if level == self._module_level else None
            elif current is not None and level == self._card_level and _CARD_HEADING.match(raw):
                starts.add(current)
        return starts


class MarkdownCleanEngineeringModel(CleanEngineeringModel):
    module_type = MarkdownModule

    def __init__(self, name: str = "", sequential_order: int = 1, graph: Optional["Graph"] = None) -> None:
        super().__init__(name, sequential_order, graph)
        # The card document it was read from; none for a plain model document.
        self._cards: Optional[CardDocument] = None

    def parse(self, text: str, file: str = "") -> "MarkdownCleanEngineeringModel":
        """Read a card document or a plain model document into this model's own modules, and return it."""
        headings = self._headings(text)
        card_levels = [level for _index, level, raw in headings if _CARD_HEADING.match(raw)]
        self.modules = []
        self._cards = None
        if card_levels and min(card_levels) - 2 >= 1:
            self._cards = CardDocument(self, min(card_levels))
            self._cards.read(text, headings)
        else:
            self._read_modules(text)
        return self

    def _read_modules(self, text: str) -> None:
        """A plain model document: a module under each `#` heading. The heading names it on its own line: code holds
        no module name, so markdown written from code has a heading with no words, and the class heading under it is a
        class, never the module's name."""
        for block in re.split(r"(?m)^(?=#\s)", text):
            heading = re.match(r"^#[ \t]*(.*)", block.strip())
            if heading is None:
                continue
            module = MarkdownModule(name=_heading_words(heading.group(1)), sequential_order=len(self.modules) + 1)
            module.read_body(block.strip()[heading.end():].lstrip("\n"))
            module.keep_text(block.rstrip("\n") + "\n")
            self.modules.append(module)

    def _headings(self, text: str) -> List[tuple]:
        """(line index, level, line) for each heading outside a fenced block."""
        found = []
        fenced = False
        for index, line in enumerate(text.splitlines()):
            if _FENCE.match(line):
                fenced = not fenced
                continue
            heading = _HEADING.match(line)
            if heading and not fenced:
                found.append((index, len(heading.group(1)), line))
        return found

    def render(self, canonical: CleanEngineeringModel, written: Written = Written()) -> str:
        """Write this model; handed another model, a markdown one writes itself and any other is written by a model
        of its own, read from previous, the file this render replaces, so the file keeps its own text around the
        classes canonical changed. A practice keeps one model per format and renders every model through it, so
        another model is never translated into this one, whose classes would keep the names and the prose of the
        model rendered before."""
        if isinstance(canonical, MarkdownCleanEngineeringModel):
            return canonical._written()
        own = type(self)()
        own.parse(written.previous or "")
        # Translation overwrites the parsed objects in place, so the words the document held are kept apart first.
        earlier = own.clone()
        own.translate_from(canonical)
        if not canonical.writes_prose:
            own.take_words_from(earlier)
        own._link_callees(written.folder)
        return own._written()

    def _link_callees(self, folder: Optional[Path]) -> None:
        """Write each call a member makes on a class this document holds as a link to that class's heading,
        `[Ledger](#ledger).record`, and each call on a class another model document describes as a link to the heading
        of its card there, `[Ledger](../billing/.context/billing-model.md#ledger).record`, linked from folder, the folder
        the document is written in; either link tells the graph which class the call means. An operation drawn from the
        knowledge graph knows the card of each class it calls (``Operation.callee_cards``). A call on a class neither
        this document nor another describes stays in the code's words, since no heading is written for it."""
        headed = (oclass for oclass in self.every_class() if isinstance(oclass, MarkdownOoadClass) and oclass.has_own_heading)
        anchors = {oclass.name: f"#{heading_anchor(oclass.heading([]).card_text())}" for oclass in headed}
        for oclass in self.every_class():
            for member in oclass.properties:
                member.callees = [_linked_call(callee, anchors) for callee in member.callees]
            for operation in oclass.operations:
                cards = {callee: _linked_from(folder, card) for callee, card in operation.callee_cards.items() if card is not None}
                operation.callees = [_linked_call(callee, anchors, cards.get(callee)) for callee in operation.callees]


    def _written(self) -> str:
        if self._cards is not None:
            return self._cards.render()
        return "\n".join(module.render() for module in self.modules)


def calls_without_card(model: CleanEngineeringModel) -> List[str]:
    """Each call an operation of model, drawn from the knowledge graph, makes on a class the graph joined it to that no
    model document describes and model does not hold, as `Cart.add -> Audit.note`: a model document written from model
    writes those calls in the code's words, since no heading is written for their classes."""
    held = {oclass.name for oclass in model.every_class()}
    return [
        f"{oclass.name}.{operation.name} -> {callee}"
        for oclass in model.every_class()
        for operation in oclass.operations
        for callee, card in operation.callee_cards.items()
        if card is None and _CALL_ON_CLASS.match(callee) and _CALL_ON_CLASS.match(callee).group("owner") not in held
    ]


def _linked_from(folder: Optional[Path], card: "LinkTarget") -> str:
    """The link to card, a class card's heading in a model document, from folder; the document's whole path when no
    folder is known or it sits on another drive."""
    path = card.path.as_posix()
    if folder is not None:
        try:
            path = Path(os.path.relpath(card.path, folder)).as_posix()
        except ValueError:  # another drive on Windows
            pass
    return f"{path}#{card.anchor}"


def _linked_call(callee: str, anchors: dict[str, str], card: Optional[str] = None) -> str:
    """callee as a link to the heading of the class it is made on: the one anchors, each heading of this document by its
    class's name, holds for that class, else card, the heading of its card in another model document; callee as
    written when neither is known."""
    call = _CALL_ON_CLASS.match(callee)
    if call is None:
        return callee
    target = anchors.get(call.group("owner")) or card
    return f"[{call.group('owner')}]({target}).{call.group('rest')}" if target else callee
