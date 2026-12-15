"""ClassMove. A class moved to another code file (``ooad-class.move_to``): its declaration taken there with the imports its
lines read, every file that imported it from its old module importing it from the new one, its card taken to the model
document that describes the new file's folder, and the knowledge graph reading every file it wrote again (card
fd950eebb615)."""

from __future__ import annotations

from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any, Optional

from harness.annotations.name import Name
from harness.graph.location import Location
from harness.markdown.format import Format

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
    from cdd_guidance.practices.clean_engineering.model.python.python_imports import ReadImports
    from harness.graph.graph import Node

# The kind of node the graph holds a class of the code as.
_CLASS_TYPE = "OoadClass"
# How a model document of a folder is named, in the folder's .context.
_MODEL_DOCUMENTS = "*-model.md"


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
            raise ClassNotMovable(self._class, self._to, f"{self._format} writes no import yet, so the files that import it would break")
        target = self.target
        if PurePosixPath(target).suffix != PurePosixPath(self._place.file).suffix:
            raise ClassNotMovable(self._class, self._to, f"it is declared in {self._format}, and {target} is not")
        if self.changes_nothing:
            return self
        if not (self._root / target).parent.is_dir():
            raise ClassNotMovable(self._class, self._to, f"no folder {PurePosixPath(target).parent} is there")
        if any(node.name == self._class.name and node.source is not None and node.source.file == target for node in self._in_graph.nodes(_CLASS_TYPE)):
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
        before, then = self._written.loads(self._root), self._written.loads(self._root, after)
        for file in after:
            ring = then.way(target, file) if file != target else []
            if ring and self._loads_target(file, after[file]) and not (file != source and before.way(source, file)):
                raise ClassNotMovable(self._class, self._to, f"{file} would import it from {target}, which loads {file} ({', '.join(ring)}), so neither file would load")

    def _loads_target(self, file: str, lines: list[str]) -> bool:
        """Whether file, of lines, imports the class from its new file as it loads."""
        return f"{self._written.import_module_of(self.target)}.{self._class.name}" in self._written.file_imports(lines, file).modules_loaded()

    def _files_after(self) -> dict[str, list[str]]:
        """The lines the move leaves in each code file it writes, before any is written."""
        source, target = self._place.file, self.target
        old, new = self._written.import_module_of(source), self._written.import_module_of(target)
        held, block = self._held(source), list(self._written.span_lines_read(self._texts, self._place).text)
        at = next((at for at in range(len(held)) if held[at: at + len(block)] == block), 0)
        needed = self._written.file_imports(held, source).lines_read_by(block, old, self._class.name)
        return {
            source: self._source_lines([*held[:at], *held[at + len(block):]], source, new),
            target: self._target_lines(target, old, block, needed),
            **{file: self._written.file_imports(self._held(file), file).with_name_moved(self._class.name, old, new) for file in self._importers(source, target)},
        }

    @property
    def target(self) -> str:
        """The code file the class goes in, by its path from the project: to, or a file named for the class in the
        folder to names."""
        if PurePosixPath(self._to).suffix:
            return PurePosixPath(self._to).as_posix()
        return (PurePosixPath(self._to) / f"{Name(self._class.name).snake}{PurePosixPath(self._place.file).suffix}").as_posix()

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
        source, target = self._place.file, self.target
        old, new = self._written.import_module_of(source), self._written.import_module_of(target)
        importers = self._importers(source, target)
        lines = self._written.span_lines_edited(self._texts, self._place, "move_to")
        block = list(lines.text)
        held = self._held(source)
        needed = self._written.file_imports(held, source).lines_read_by(block, old, self._class.name)
        lines.taken_out_apart()
        left = self._held(source)
        if (kept := self._source_lines(left, source, new)) != left:
            self._write(source, kept)
        self._write(target, self._target_lines(target, old, block, needed))
        written = [source, target, *(file for file in importers if self._import_moved(file, old, new)), *self._card_moved(target)]
        self._texts.write_held()
        self._removed_if_empty(source)
        self._class.persisted_on.reads.refresh([str(self._root / file) for file in dict.fromkeys(written)], apart=False, checks=False)
        return next((node for node in self._in_graph.nodes(_CLASS_TYPE) if node.name == self._class.name and node.source is not None and node.source.file == target), None)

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

    def _source_lines(self, held: list[str], source: str, new: str) -> list[str]:
        """held, the lines of the file the class left, with the class imported from new when the file still reads it."""
        imports = self._written.file_imports(held, source)
        return imports.with_import(new, self._class.name) if imports.reads(self._class.name) else held

    def _target_lines(self, target: str, old: str, block: list[str], needed: ReadImports) -> list[str]:
        """The lines of target with block at their end, two blank lines above it, the imports it needs among target's
        own, and the class imported from old no more."""
        held = self._written.file_imports(self._held(target), target).with_name_moved(self._class.name, old, "") if self._is_there(target) else []
        while held and not held[-1].strip():
            held.pop()
        if held:
            lines = self._written.file_imports([*held, "", "", *block], target).with_lines(needed.lines)
        else:
            future = [line for line in needed.lines if line.startswith("from __future__")]
            rest = [line for line in needed.lines if line not in future]
            lines = [*future, *([""] if future and rest else []), *rest, *(["", ""] if needed.lines else []), *block]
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

    def _import_moved(self, file: str, old: str, new: str) -> bool:
        """Have file import the class from new where it imported it from old; whether it did."""
        held = self._held(file)
        moved = self._written.file_imports(held, file).with_name_moved(self._class.name, old, new)
        if moved == held:
            return False
        self._write(file, moved)
        return True

    def _removed_if_empty(self, source: str) -> None:
        """Remove the file the class left when it declares nothing more, only its doc comment and imports."""
        if self._written.file_imports(self._held(source), source).declares_nothing:
            (self._root / source).unlink()

    ## its card

    @property
    def _card(self) -> Optional[Location]:
        """Where its card is: its place in a model document; none for a class no card describes."""
        place = self._node.places.get("markdown")
        return place if place is not None and PurePosixPath(place.file).match(_MODEL_DOCUMENTS) else None

    @property
    def _card_goes(self) -> bool:
        """Whether its card leaves its document: one that does not describe the folder the class goes to."""
        described = PurePosixPath(self._card.file).parent.parent
        folder = PurePosixPath(self.target).parent
        return not (described == PurePosixPath(".") or described in (folder, *folder.parents))

    def _document_of(self, file: str) -> Optional[str]:
        """The model document nearest above file, by its path from the project; none when no folder above it has one."""
        for folder in PurePosixPath(file).parents:
            found = sorted((self._root / folder / ".context").glob(_MODEL_DOCUMENTS))
            if found:
                return found[0].relative_to(self._root).as_posix()
        return None

    def _card_moved(self, target: str) -> list[str]:
        """Take its card out of its document and write it at the end of the one that describes target's folder, when
        it leaves; the documents written."""
        if self._card is None or not self._card_goes:
            return []
        document = self._document_of(target)
        markdown = self._class._written_by("markdown")
        lines = markdown.heading_lines_class(self._node, self._texts, self._card)
        card = list(lines.text)
        while card and not card[-1].strip():
            card.pop()
        lines.taken_out_with_under()
        held = self._held(document)
        while held and not held[-1].strip():
            held.pop()
        self._write(document, [*held, "", *card])
        return [self._card.file, document]

    @property
    def files(self) -> list[str]:
        """Each file the move may write, by its path from the project, asked before it is made: the file the class
        leaves, the one it goes to, each that may import it, and the model documents its card leaves and joins, so one
        who makes the move with other edits can keep what they hold and put it back when an edit fails (card
        f70a15909df9)."""
        source, target = self._place.file, self.target
        cards = [self._card.file, self._document_of(target)] if self._card is not None and self._card_goes else []
        return list(dict.fromkeys([source, target, *self._importers(source, target), *cards]))
