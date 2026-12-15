"""A building block or a domain event as the code of its aggregate declares it: a class, which an edit of the block writes
with the document, so the domain model, the code and the knowledge graph say the same (cards 593fe059c14b and
73f62b9364a9)."""

from __future__ import annotations

import ast
import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.model.member_lines import MemberLines
from cdd_guidance.practices.clean_engineering.model.python.python_imports import PythonImports, annotations_of
from cdd_guidance.practices.clean_engineering.model.type_imports import TypeImports
from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateRuleBroken
from cdd_guidance.practices.ddd.model.class_names_used import ClassNamesUsed
from cdd_guidance.practices.ddd.model.code_kept import CodeKept, CodeNotKept
from cdd_guidance.practices.ddd.model.code_members import MembersInCode
from harness.graph.moved_in_graph import MovedInGraph

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model import Operation
    from cdd_guidance.practices.clean_engineering.model.code_class_model import CodeClass
    from cdd_guidance.practices.clean_engineering.model.code_lines import CodeLines
    from cdd_guidance.practices.ddd.model.block_links import BlockLinks, LinkChange
    from cdd_guidance.practices.ddd.model.building_blocks import DomainClass
    from harness.graph.graph import Location, Node


class ClassInCode:
    """*ClassInCode* is block, a building block or an event of the graph, as the code of its aggregate declares it, before
    an edit of it: the class it is by (``isA``), or none. An edit of it is made of its own kind, such as
    *ClassRenamedInCode*, checked as it is asked for, so one refused writes no line, and gives each file it may write
    (``files``), which is put back when the edit fails. This one, for an edit that changes no code, writes nothing."""

    def __init__(self, block: Node) -> None:
        self._block = block
        self._reading = block.practice.reading
        self._aggregate = self._reading.in_graph.edge_index.direct_parent(block)
        self._root = Path(self._reading.in_graph.source_root)
        # The class code declares the block as; none when no code does.
        self._declared = next((edge.child for edge in self._reading.in_graph.edge_index.from_parent("isA", block) if edge.child.source is not None), None)
        self._class = OoadClass.from_graph_node(self._declared, self._declared.practice) if self._declared is not None else None
        self._format = self._class.lines_format if self._class is not None else ""

    @property
    def declared_class(self) -> OoadClass | None:
        """The class code declares the block as; none when no code does."""
        return self._class

    @property
    def files(self) -> list[str]:
        """Each code file the edit may write, by its path from the project."""
        return []

    def made(self) -> None:
        """Write the edit, once the document holds it, and have the graph read what it wrote again with the document,
        as a read of them all joins them."""
        if self.files:
            self._written_and_kept()
            self._read_again()

    def written(self) -> None:
        """Write the edit, and leave the graph to read what it wrote once every format has written it."""
        if self.files:
            self._written_and_kept()

    @property
    def _taken(self) -> set[str] | None:
        """The names the edit takes out of its files and the types it changes, so anything else a person wrote there
        stays (*CodeKept*); none for an edit that takes out or moves whole classes, or renames them."""
        return None

    def _written_and_kept(self) -> None:
        """Write the edit, then have each of its files keep what a person wrote there and be read by its language;
        refused else, each as it was (*CodeNotKept*)."""
        texts = self._reading.graph.file_texts
        before = {file: list(texts.of(self._root / file)) for file in self.files if (self._root / file).is_file()}
        taken = self._taken
        self._written()
        try:
            for file, lines in before.items():
                if (self._root / file).is_file():
                    CodeKept(file, lines).check(texts.of(self._root / file), taken)
        except CodeNotKept:
            for file, lines in before.items():
                texts.write(self._root / file, lines)
            raise

    @property
    def left_alone(self) -> list[str]:
        """Each line of code the edit left as a person wrote it, for that person to look at: `order.py line 31: ...`."""
        return []

    def _written(self) -> None:
        """Write the edit in each of its files."""

    def _refused_over(self, edit: str, reading: list[str]) -> None:
        """Refuse edit while reading, files that still read its class, are not none (*AggregateRuleBroken*)."""
        if reading:
            raise AggregateRuleBroken(f"{edit} {self._block.path}", f"{', '.join(reading)} still reads its class {self._class.name}; take it out of there first")

    def _lines_of(self, edit: str) -> CodeLines:
        """The lines its class is declared on, as they are now, for edit to write."""
        return self._class._written_by(self._format).span_lines_edited(self._class.persisted_on.file_texts, None, edit)

    def _lines_at(self, place: Location) -> list[str]:
        return self._reading.graph.file_texts.of(self._root / place.file)[place.start_line - 1:place.end_line]

    def _declared_now(self) -> Node:
        """Its class in the graph once the edit is written: the read of what it wrote made the class a node anew."""
        named = [each for each in self._declared.practice.reading.in_graph.nodes("OoadClass") if each.name == self._declared.name]
        return next(each for each in named if each.source is not None and each.source.file == self._declared.source.file)

    def _read_again(self) -> None:
        graph, document = self._reading.graph, self._reading.document_place(self._aggregate).file
        graph.file_texts.write_held()
        graph.reads.refresh([str(self._root / file) for file in [*self.files, document]], apart=False, checks=False)


class ClassRenamedInCode(ClassInCode):
    """The block called name: its class, each import of it and each use an import gives it (*ClassReferences*)."""

    def __init__(self, block: Node, name: str) -> None:
        super().__init__(block)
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
                raise AggregateRuleBroken(f"renaming {self._block.path}", f"{file} line {other.source.start_line} declares a class called {self._name} already")

    @property
    def files(self) -> list[str]:
        return self._files

    def _written(self) -> None:
        self._class.rename(self._name)

    @property
    def left_alone(self) -> list[str]:
        """Each line of a card that may name the block, where neither the card nor the code says which class it means."""
        return self._class.__dict__.get("_cards_left_naming", []) if self._class is not None else []


class ClassRemovedInCode(ClassInCode):
    """The block taken out: its class, with its decorators and its doc comment. Refused while other code imports it, or
    makes one, since that code would no longer run (*AggregateRuleBroken*); a type that names it stays, as the document
    keeps the types that name a block taken out."""

    def __init__(self, block: Node) -> None:
        super().__init__(block)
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


class ClassLinkedInCode(ClassInCode):
    """The block linked by links as change leaves it: what its operations take declared again, with the import of each
    type they then name, and the operation added that takes the first. Taking a class out is refused while the block's
    code still uses it (*AggregateRuleBroken*), since that code would read what it is handed no more, or another
    object in its place. An operation its class declares in a way no edit can write, such as an arrow function it holds
    as a property, stays as it is, with no second one beside it. That one, and each line that calls an operation declared
    again, is a person's to change (``left_alone``)."""

    def __init__(self, block: Node, links: BlockLinks, change: LinkChange) -> None:
        super().__init__(block)
        self._links = links
        self._change = change
        # The operations the edit declares again.
        self._declared_again: list[str] = []
        # The operation the edit would write and leaves instead, since the class declares it unread, said with its line.
        self._unread = ""
        if self._class is not None and change.out:
            self._refused_while_used()

    @property
    def files(self) -> list[str]:
        return [self._declared.source.file] if self._declared is not None else []

    def made_on(self, card: DomainClass) -> None:
        """Make the link's edit on card, the block's in its document, whose operation the code then takes it by too."""
        self._links.made_on(card, self._change)
        self._change = self._change._replace(taken_by=self._links.taken_by(card, self._change.into))

    def _refused_while_used(self) -> None:
        """Refuse to take the class out while a line of the block's code, as the edit would leave it, names it or reads
        what was handed as it, naming each such line as it stands now."""
        lines, read = self._read_as_declared()
        held = [(each.name, self._links.handed(each, self._change.out)) for each in read.operations]
        edited = MembersInCode(read, lines.text).edited(self._edit)
        used = ClassNamesUsed.from_file(edited, self._declared.source.file)
        after = {each.name: each for each in self._read(edited).operations}
        left = {*used.naming(self._change.out), *(line for name, parameters in held if name in after for line in used.reading(after[name], parameters))}
        if left:
            still = [f"{lines.place.file} line {lines.place.line + at}: {lines.text[at].strip()}" for at in _places_before(lines.text, edited, left)]
            raise AggregateRuleBroken(f"taking {self._change.out} off {self._block.path}", f"its code still uses it; change these lines first: {'; '.join(still)}")

    @property
    def _taken(self) -> set[str]:
        out = self._change.out
        if self._class is None or not out:
            return set()
        _lines, read = self._read_as_declared()
        handed = [each for operation in read.operations for each in operation.parameters if out in re.findall(r"[\w$]+", each.type_hint or "")]
        return {out, *(word for each in handed for word in re.findall(r"[\w$]+", f"{each.name} {each.type_hint}"))}

    def _edit(self, read: CodeClass) -> None:
        self._links.made_on(read, self._change)

    def _read_as_declared(self) -> tuple[CodeLines, CodeClass]:
        """The lines its class is declared on, and the class as its language reads them."""
        lines = self._lines_of("link")
        return lines, self._read(lines.text)

    def _read(self, lines: list[str]) -> CodeClass:
        return self._class._written_by(self._format).span_read(lines, self._declared.practice.formats.adapter_class(self._format))

    def _written(self) -> None:
        lines, read = self._read_as_declared()
        heads = {each.name: _parameters_of(each) for each in read.operations}
        self._unread = self._declared_unread(lines, read)
        if self._unread:
            return
        members = MembersInCode(read, lines.text)
        members.written_over(lines, self._edit, TypeImports(self._class, self._format, lines.place))
        self._declared_again = [each.name for each in read.operations if heads.get(each.name, "") not in ("", _parameters_of(each))]

    def _declared_unread(self, lines: CodeLines, read: CodeClass) -> str:
        """The line of the operation the edit would write, the card's that takes the class put in or one it adds, when read, the
        class on lines, declares it in a way its language's adapter does not read (``MembersInCode.unread_for``), said for a person."""
        unread = MembersInCode(read, lines.text).unread_for(self._edit, self._change.taken_by) if self._change.into else None
        if unread is None:
            return ""
        name, line = unread
        return f"{lines.place.file} line {lines.place.line + line - 1}: {name} stays as it was, since it is not declared as a method an edit can write; change it there as its card now says"

    @property
    def left_alone(self) -> list[str]:
        """The operation the edit could not write; else each parameter of an operation it declared again that its card
        does not show, with the line it is kept on, and each line of code that calls such an operation with what it took
        before."""
        if self._unread:
            return [self._unread]
        if not self._declared_again:
            return []
        return [*self._kept_unshown, *self._still_calling]

    @property
    def _kept_unshown(self) -> list[str]:
        place = self._declared_now().source
        lines = [line.rstrip("\r\n") for line in self._lines_at(place)]
        members = MemberLines(self._read(lines), lines)
        return [
            f"{place.file} line {place.start_line + line - 1}: {name} keeps `{' '.join(unshown.split())}`, which its card does not show"
            for name in self._declared_again for unshown, line in members.unshown_parameters(name).items()
        ]

    @property
    def _still_calling(self) -> list[str]:
        in_graph, declared = self._declared.practice.reading.in_graph, self._declared_now()
        references = OoadClass.from_graph_node(declared, declared.practice).references
        operations = [each for each in in_graph.edge_index.direct_children(declared) if each.type == "Operation" and each.name in self._declared_again]
        called = {(file, place.line) for each in operations for file, places in references.callers_of(each).places.items() for place in places}
        return [f"{references.relative(file)} line {line}: {references.lines_now(file)[line - 1].strip()}" for file, line in sorted(called)]


def _parameters_of(operation: Operation) -> str:
    return f"({', '.join(f'{each.name}: {each.type_hint}' for each in operation.parameters)})"


def _places_before(before: list[str], after: list[str], lines: set[int]) -> list[int]:
    """Where, among before, each of lines of after was, lines counted from 1: a line the edit rewrote is at the place of
    the one it took the place of."""
    edits = SequenceMatcher(None, before, after, autojunk=False).get_opcodes()
    return sorted({min(was + at - 1 - first, max(was, end - 1)) for at in lines for _kind, was, end, first, last in edits if first < at <= last})


def _needs(lines: list[str], name: str, file: str) -> bool:
    """Whether file, a code file of lines, needs the class called name to run: anywhere but in a type in Python, whose
    types are read as it loads unless it puts that off; where it makes one in another language."""
    if not file.endswith(".py"):
        return any(re.search(rf"(?<![\w$.]){re.escape(name)}\s*\(", line) for line in lines)
    tree = ast.parse("\n".join(lines))
    in_types = {id(node) for annotation in annotations_of(tree) for node in ast.walk(annotation)}
    read = any(isinstance(node, ast.Name) and node.id == name and id(node) not in in_types for node in ast.walk(tree))
    return read or PythonImports(lines, file).needs_as_it_loads(name)
