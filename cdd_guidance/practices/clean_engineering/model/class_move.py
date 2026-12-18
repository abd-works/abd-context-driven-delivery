"""ClassMove. A class moved to another code file (``ooad-class.move_to``): its declaration taken there with the imports its
lines read, every file that imported it from its old module importing it from the new one, its card taken to the model
document that describes the new file's folder, and the knowledge graph reading every file it wrote again (card
fd950eebb615)."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any, Optional

from cdd_guidance.practices.source_code import ImportRoots
from harness.annotations.name import Name
from harness.graph.location import Location
from harness.markdown.format import Format

from cdd_guidance.practices.clean_engineering.reading.folder_facts import folders_of
from cdd_guidance.practices.clean_engineering.model.moved_cards import MODEL_DOCUMENTS, CardAt, MovedCards, document_describing, documents_linking, leaves_its_document

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
    from cdd_guidance.practices.clean_engineering.model.python.python_imports import PythonImports, ReadImports
    from harness.graph.graph import Node


class ClassNotMovable(LookupError):
    """A class was asked to move where it cannot go, or a language that cannot write the move yet declares it; nothing is
    written. It names the class, where it was asked to go, and why."""

    def __init__(self, oclass: "OoadClass", to: str, why: str) -> None:
        super().__init__(f"{oclass.name} cannot be moved to {to}: {why}")
        self.to = to


class ClassMove:
    """The move of oclass, a class standing on its node of the knowledge graph, to to: a code file of the project, by
    its path from the project, new or already there, or a module's folder, where it goes in a file named for it, as
    ``Ledger`` goes in ``ledger.py``."""

    def __init__(self, oclass: "OoadClass", to: str) -> None:
        self._class = oclass
        self._to = to
        self._node: Node = oclass._graph_node
        self._root = Path(self._node.practice.reading.in_graph.source_root)
        self._texts = oclass.persisted_on.file_texts
        code = next(((format, place) for format, place in self._node.places.items() if Format(format).is_code), None)
        self._format, self._place = code if code is not None else ("", None)

    def checked(self) -> ClassMove:
        """This move, once nothing refuses it before a line is written (*ClassNotMovable*): a class no code declares, or
        declared in a language whose code writes no import yet; a file of another language, a folder not there, and a
        file declaring a class of its name already; and a class with a card that no model document above the new file
        would describe; a file that reaches it through its module, which no import names it in; a file it is moved to that
        reads it as it loads, before its declaration there; and a move that leaves two files each loading the other
        first. A move to the file it is declared in changes nothing (``changes_nothing``)."""
        if self._place is None:
            raise ClassNotMovable(self._class, self._to, "no code declares it, so there is no declaration to move")
        if self._written.file_imports([], "") is None:
            raise ClassNotMovable(self._class, self._to, f"{self._place.file} is written in {self._format}, and only a Python class can be moved by its tool yet, since no other language's imports of it are written again. Nothing is written. Move its code to {self.target} and its card by hand, correct each import of it, then call graph.refresh with the files you changed")
        target = self.target
        if PurePosixPath(target).suffix != PurePosixPath(self._place.file).suffix:
            raise ClassNotMovable(self._class, self._to, f"it is declared in {self._format}, and {target} is not")
        if self.changes_nothing:
            return self
        if not (self._root / target).parent.is_dir():
            raise ClassNotMovable(self._class, self._to, f"no folder {PurePosixPath(target).parent} is there")
        if any(self._class.loads_type(node.type) and node.name == self._class.name and node.source is not None and node.source.file == target for node in self._in_graph.nodes()):
            raise ClassNotMovable(self._class, self._to, f"{target} declares a class of its name already")
        if self._card is not None and self._card_goes and self._document_of(target) is None:
            raise ClassNotMovable(self._class, self._to, f"its card is in {self._card.file}, and no model document describes {PurePosixPath(target).parent}")
        self._refused_if_unreachable()
        return self

    def _refused_if_unreachable(self) -> None:
        """Refuse a move that would leave a file reading the class where it is no more, or a file that cannot load."""
        source, target, name = self._place.file, self.target, self._class.name
        reached = {file: sorted({place.line for place in self._class.references.names_in(self._root / file).through_modules(name, {source})}) for file in (*self._importers(source, target), target) if self._is_there(file)}
        through = [f"{file} line {', '.join(map(str, lines))}" for file, lines in reached.items() if lines]
        if through:
            raise ClassNotMovable(self._class, self._to, f"its module is named in front of it in {'; '.join(through)}; import the class by its name there first")
        if self._is_there(target) and self._written.file_imports(self._held(target), target).needs_as_it_loads(name):
            raise ClassNotMovable(self._class, self._to, f"{target} reads it as it loads, before the end of the file, where its declaration goes")
        after = self._files_after()
        for file, lines in after.items():
            self._written.refused_if_unreadable(file, self._held(file), lines)
        before, then = self._written.loads(self._root), self._written.loads(self._root, after)
        for file in after:
            ring = then.way(target, file) if file != target else []
            if ring and self._loads_target(file, after[file]) and not (file != source and before.way(source, file)):
                raise ClassNotMovable(self._class, self._to, f"{file} would import it from {target}, which loads {file} ({', '.join(ring)}), so neither file would load")

    def _loads_target(self, file: str, lines: list[str]) -> bool:
        """Whether file, of lines, imports the class from its new file as it loads."""
        return f"{self._module_for(self.target, file)}.{self._class.name}" in self._imports(lines, file).modules_loaded()

    def _module_for(self, file: str, importer: str) -> str:
        """The module importer imports file as: `shop.ledger` for `src/shop/ledger.py` where the project reads its
        modules from `src/` (*ImportRoots*)."""
        return self._written.import_module_of(file, self._roots.own_root_of(file, importer))

    def _imports(self, lines: list[str], file: str) -> "PythonImports":
        return self._written.file_imports(lines, file, self._roots.own_root_of(file))

    def _without_the_class(self, lines: list[str], file: str, new: str) -> list[str]:
        """lines, those of file, with the class imported from the module new, or by no import where new is empty, instead
        of from the file it leaves, by whichever path an import there names that one."""
        for module in self._roots.modules_of(self._place.file, file):
            lines = self._imports(lines, file).with_name_moved(self._class.name, module.replace("/", "."), new)
        return lines

    @cached_property
    def _roots(self) -> ImportRoots:
        """The folders the project's imports are read from, as they stand before the move."""
        return ImportRoots(self._root)

    def _files_after(self) -> dict[str, list[str]]:
        """The lines the move leaves in each code file it changes, before any is written: the file the class goes to
        first and the one it leaves last, so a write that fails never leaves it in neither."""
        source, target = self._place.file, self.target
        held, lines = self._held(source), self._written.span_lines_edited(self._texts, self._place, "move_to")
        block = list(lines.text)
        needed = self._imports(held, source).lines_read_by(block, self._module_for(source, target), self._class.name)
        moved = {file: self._without_the_class(self._held(file), file, self._module_for(target, file)) for file in self._importers(source, target)}
        return {
            target: self._target_lines(target, block, needed),
            **{file: after for file, after in moved.items() if after != self._held(file)},
            source: self._source_lines(lines.file_without(), source, needed),
        }

    @property
    def target(self) -> str:
        """The code file the class goes in, by its path from the project: to, or a file named for the class in the
        folder to names."""
        if PurePosixPath(self._to).suffix:
            return PurePosixPath(self._to).as_posix()
        return (PurePosixPath(self._to) / f"{Name(self._class.name).snake}{PurePosixPath(self._place.file).suffix}").as_posix()

    @property
    def path_given(self) -> str | None:
        """The path the move gives the class on the knowledge graph, since a class's path names its folder and not its
        file: its own last level under the folder it goes to (``_folder_path``); none when no code declares it."""
        if self._place is None:
            return None
        last = self._node.path.rpartition("/")[2]
        under = self._folder_path(PurePosixPath(self.target).parent.as_posix())
        return f"{under}/{last}" if under else last

    def _folder_path(self, folder: str) -> str:
        """The path on the graph of folder, by its path from the project, as a read of the code once the class is there
        places it: the module or package the graph holds there; else the package it becomes, under the nearest folder
        the graph holds above it, or the practice's root; empty for the project's own folder, whose classes stand under
        the root."""
        if folder in ("", "."):
            return ""
        held = {node.source.file: node.path for node in folders_of(self._in_graph) if node.source is not None}
        if folder in held:
            return held[folder]
        above = next((held[each.as_posix()] for each in PurePosixPath(folder).parents if each.as_posix() in held), "")
        local = Name(PurePosixPath(folder).name).kebab
        return f"{above}/{local}" if above else local

    @staticmethod
    def goes_to(file: str, to: str, name: str) -> bool:
        """Whether file, by its path from the project, is where a move of the class called name to to puts it: to
        itself, or the file named for it in the folder to names, whatever its language."""
        path = PurePosixPath(file)
        return path == PurePosixPath(to) or (path.parent == PurePosixPath(to) and path.stem == Name(name).snake)

    @property
    def changes_nothing(self) -> bool:
        """Whether the class is declared where it goes already, as a replay of its move finds it."""
        return self.target == self._place.file

    def made(self) -> Optional["Node"]:
        """Write the move in every file it changes, then have the graph read them again; answer the graph's node of the
        class in its new file. The declaration, its decorators and every line of its body go to the end of the new file,
        after the imports its lines read in the old file; the old file imports it from the new module where it still
        reads it, and is removed when it declares nothing more; each other file that imports it from the old module,
        which the graph's edges to the class and its members find, imports it from the new one. Its card goes to the
        end of the model document nearest above the new file when its own document does not describe that folder."""
        source, target, after = self._place.file, self.target, self._files_after()
        for file, lines in after.items():
            self._write(file, lines)
        written = [*after, *self._card_moved(target)]
        self._texts.write_held()
        self._removed_if_empty(source)
        self._class.persisted_on.reads.refresh([str(self._root / file) for file in dict.fromkeys(written)], checks=False)
        return next((node for node in self._in_graph.nodes() if self._class.loads_type(node.type) and node.name == self._class.name and node.source is not None and node.source.file == target), None)

    @property
    def _written(self) -> Any:
        """The class as its code's language writes it."""
        return self._class._written_by(self._format)

    @property
    def _in_graph(self) -> Any:
        return self._node.practice.reading.in_graph

    def _held(self, file: str) -> list[str]:
        """The file's lines as the graph keeps its text, without their line endings."""
        return [line.rstrip("\r\n") for line in self._texts.of(self._root / file)]

    def _write(self, file: str, lines: list[str]) -> None:
        ending = self._texts.new_line(self._root / file) if (self._root / file).is_file() else "\n"
        self._texts.write(self._root / file, [f"{line}{ending}" for line in lines])

    def _is_there(self, file: str) -> bool:
        return (self._root / file).is_file()

    def _source_lines(self, held: list[str], source: str, needed: ReadImports) -> list[str]:
        """held, the lines of the file the class left, without each import needed names that nothing left there reads
        (card dea1ebf31dac), and with the class imported from its new one when the file still reads it."""
        held = self._imports(held, source).without_unread([*needed.lines, *needed.type_lines])
        imports = self._written.file_imports(held, source)
        return imports.with_import(self._module_for(self.target, source), self._class.name) if imports.reads(self._class.name) else held

    def _target_lines(self, target: str, block: list[str], needed: ReadImports) -> list[str]:
        """The lines of target with block at their end, two blank lines above it, the imports it needs among target's
        own, each in its group, and the class imported from the file it leaves no more. A new file opens with a doc
        comment naming the class, as the file it leaves does (card dea1ebf31dac)."""
        held = self._without_the_class(self._held(target), target, "") if self._is_there(target) else []
        while held and not held[-1].strip():
            held.pop()
        if held:
            lines = self._written.file_imports([*held, "", "", *block], target).with_lines(needed.lines)
        else:
            doc = self._imports(self._held(self._place.file), self._place.file).opening_doc_for(block)
            future = [line for line in needed.lines if line.startswith("from __future__")]
            rest = [line for line in needed.lines if line not in future]
            imports = [*future, *([""] if future and rest else []), *rest]
            opening = [*doc, *([""] if doc and imports else []), *imports]
            lines = [*opening, *(["", ""] if opening else []), *block]
        return self._written.file_imports(lines, target).with_type_lines(needed.type_lines)

    def _importers(self, source: str, target: str) -> list[str]:
        """Each other code file of the class's language that may import it: those the reads of the code and the specs
        keep an import of it from (*ClassReferences* ``importing_files``), and those with a line naming the class or one
        of its members, as the graph's edges to them keep the lines (``named_on``), every practice's."""
        named, pending = set(), [self._node]
        edges = self._class.persisted_on.edges
        while pending:
            each = pending.pop()
            if id(each) not in named:
                named.add(id(each))
                pending.extend(edges.direct_children(each))
        suffix = PurePosixPath(source).suffix
        files = {file.relative_to(self._root).as_posix() for file in self._class.references.importing_files()}
        for practice in self._class.persisted_on.practices.opened.values():
            for edge in practice.reading.in_graph.edge_index.of():
                parent = edge.parent
                if id(edge.child) in named and edge.named_on and parent.source is not None and PurePosixPath(parent.source.file).suffix == suffix:
                    files.add(parent.source.file)
        return sorted(files - {source, target})

    def _removed_if_empty(self, source: str) -> None:
        """Remove the file the class left when it declares nothing more, only its doc comment and imports."""
        if self._written.file_imports(self._held(source), source).declares_nothing:
            self._texts.take_away(self._root / source)

    ## its card

    @property
    def _card(self) -> Optional[Location]:
        """Where its card is: its place in a model document; none for a class no card describes."""
        place = self._node.places.get("markdown")
        return place if place is not None and PurePosixPath(place.file).match(MODEL_DOCUMENTS) else None

    @property
    def _card_goes(self) -> bool:
        """Whether its card leaves its document: one that does not describe the folder the class goes to."""
        return leaves_its_document(self._card.file, PurePosixPath(self.target).parent.as_posix())

    def _document_of(self, file: str) -> Optional[str]:
        """The model document nearest above file, by its path from the project; none when no folder above it has one."""
        return document_describing(self._root, PurePosixPath(file).parent.as_posix())

    def _card_moved(self, target: str) -> list[str]:
        """Take its card out of its document and write it at the end of the one that describes target's folder, when
        it leaves, with each link to it and in it leading where it led (*MovedCards*); the documents written."""
        if self._card is None or not self._card_goes:
            return []
        moved = MovedCards({CardAt(self._card.file, self._card.line): self._document_of(target)}, self._text_held)
        texts = moved.texts(documents_linking(self._root, moved.documents, self._text_held))
        # Written where it goes first, so a write that fails never leaves it in neither document.
        for document in sorted(texts, key=lambda each: each == self._card.file):
            self._texts.write(self._root / document, texts[document].splitlines(keepends=True))
        return list(texts)

    def _text_held(self, file: str) -> str:
        """What file holds, as the graph keeps its text; as the disk does when the graph does not read it."""
        return "".join(self._class.references.document_lines(self._root / file))

    @property
    def files(self) -> list[str]:
        """Each file the move may write, by its path from the project, asked before it is made: the file the class
        leaves, the one it goes to, each that may import it, and the model documents its card leaves and joins, so one
        who makes the move with other edits can keep what they hold and put it back when an edit fails (card
        f70a15909df9)."""
        source, target = self._place.file, self.target
        cards = [self._card.file, self._document_of(target)] if self._card is not None and self._card_goes else []
        cards += documents_linking(self._root, filter(None, cards), self._text_held) if cards else []
        return list(dict.fromkeys([source, target, *self._importers(source, target), *cards]))
