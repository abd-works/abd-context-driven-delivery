"""FolderNode. What a module and a package share as folders of the project: each is added, renamed and moved with its
folder by a node tool (cards 92a30153e17a and 456322f0d755)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

from harness.agent_tools import agent_tool
from harness.annotations.annotation import hosted_only
from harness.annotations.name import Name
from harness.graph.change_log import NodeChange
from harness.graph.drawn_again import DrawnBefore
from harness.graph.edit_write import EditWrite
from harness.graph.graph import Graph, Node
from harness.graph.persistent_node import DRAWN_FORMATS, persisted
from harness.graph.skipped_folders import CONTEXT_FOLDER
from harness.installation.data_class import data_field
from harness.markdown.format import Format
from harness.mcp.mcp_annotations import mcp

from cdd_guidance.practices.clean_engineering.model.module_card_files import NewModule, why_no_folder
from cdd_guidance.practices.clean_engineering.model.module_context_files import CARD_NAME
from cdd_guidance.practices.clean_engineering.model.module_drawings import ModuleDrawings
from cdd_guidance.practices.clean_engineering.model.module_move import ModuleMove, ModuleNotMovable
from cdd_guidance.practices.clean_engineering.model.moved_cards import document_describing
from cdd_guidance.practices.clean_engineering.model.new_class import NewClass
from cdd_guidance.practices.clean_engineering.model.ooad_node import OoadNode
from cdd_guidance.practices.clean_engineering.model.package_files import NewPackage, code_files_in
from cdd_guidance.practices.clean_engineering.reading.folder_facts import FOLDER_TYPES

_MOVE_UNDER, _NEW_CLASS, _NEW_PACKAGE, _RENAME = "move_under", "new_class", "new_package", "rename"
# The two types of folder the graph reads, as the reading names them.
_MODULE, _PACKAGE = FOLDER_TYPES


def _is_same_name(one: str, other: str) -> bool:
    """Whether one and other, a folder's name and one a person gives it, are spellings of the same words."""
    return Name(one).kebab == Name(other).kebab


@hosted_only
class FolderNode(OoadNode):
    """A folder of the project the graph reads as a node: a module, which its card describes, or a package, which holds
    code and no card. Its node tools add a class or a package in it, rename it and move it, with everything in it and each import,
    link and setting of the project that names it."""

    # The class of each type of folder node, by the type the graph gives it.
    kinds_by_type: dict[str, type[FolderNode]] = {}
    # What its own new_class, new_module, new_package and move_under add and move it under, written by hand, so no tool
    # is made for them (*DeclaredTools*); the Knowledge Graph's + and drop read them (*NodeKind*).
    child_kinds = {"Class": {}, "Module": {}, "Package": {}}
    movable_under = ("Module", "Package")

    def __init_subclass__(cls, **named: Any) -> None:
        super().__init_subclass__(**named)
        FolderNode.kinds_by_type.setdefault(cls._semantic_type_name, cls)

    @mcp
    @agent_tool
    @persisted
    def new_package(self, name: str, description: str = "") -> FolderNode:
        """Add a package called name, the name of its folder, inside this folder, and answer it: a folder of code with no
        module card of its own, opened by the one file that makes it a package, `__init__.py` with description as its
        docstring beside Python code, `index.ts` or `index.js` with description as its comment beside scripts. Refused
        before any line is written: a folder that holds code or a card already, a name that is no folder's or no Python
        package's, one in another casing than a folder there, one no read of the project enters, such as `build`, and a
        folder beside no code, which says no language (*PackageNotAddable*). Give it classes next, with
        `package.new_class` or `ooad-class.move_to`."""
        added = NewPackage(self.persisted_on, self._source_root_read, self._folder, name, description).checked()
        added.made()
        return self._standing_in(added.folder)

    @mcp
    @agent_tool
    @persisted
    def new_module(self, name: str, description: str = "") -> FolderNode:
        """Add a module called name, the name of its folder, inside this folder, a module's or a package's, and answer it: its card
        (`.context/module-context.md`) is written with description as its purpose, in a folder made for it or one
        already there, and no other file is. Refused before any line is written: a folder that has a card, a name that is
        no folder's, one in another casing than a folder there, and one no read of the project enters, such as `build`
        (*ModuleNotAddable*). Give its seam and its dependencies next, with `module.edit_field` and
        `module.set_dependencies`."""
        added = NewModule(self.persisted_on, self._source_root_read, self._folder, name, description).checked()
        added.made()
        return self._standing_in(added.folder)

    @mcp
    @agent_tool
    @persisted
    def new_class(self, name: str, description: str = "", code_file: str = "") -> OoadNode:
        """Add a class called name to this folder, and answer it. It is declared in code_file, a code file of the folder,
        new or there already, such as one that declares no class yet, where it goes after what the file holds; with none
        given, in one named for it: `cart_line.py` for `CartLine`, `cart-line.ts` in TypeScript. description is its doc
        comment there and the intent of its card, which goes at the end of the model document nearest above the folder,
        unless the document has a card of it already. A module with no model document takes it in code alone, and one no
        code is near takes its card alone. Refused before any line is written: a name that is no class's or that a class
        of the folder has, and a file that is no code file of the folder (*ClassNotAddable*)."""
        node = NewClass(self._graph_node, name, description, code_file).checked().made()
        self._added = node
        return self._class_at(node)

    def _class_at(self, node: Node) -> OoadNode:
        """The class node holds, as its node tools edit it, named by the file that declares it."""
        # The class of a class is made from this one's module, so it is not there as this one is made.
        from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass

        return OoadClass.from_graph_node(node, node.practice, node.source.file)

    def lines_written_in(self, format: str, change: NodeChange) -> bool:
        """Write change as every node does; a class added is drawn again in the drawing beside the model document that
        describes this folder."""
        if change.operation != _NEW_CLASS or format not in DRAWN_FORMATS:
            return super().lines_written_in(format, change)
        document = document_describing(self._source_root_read, self._folder)
        return document is None or self._module_drawings.document_drawn(format, document)

    @mcp
    @agent_tool
    @persisted
    def rename(self, name: str) -> FolderNode:
        """Call this module or package name, the new name of its folder, and answer it there: the folder, with every module and
        every file in it, gets that name where it is, a module's card and each import, link, dependency and setting that names it
        are rewritten, and each line that still names the old place is named in mentions_left, as ``move_under`` does and
        is refused (*ModuleNotMovable*), also for a name no folder can have. A folder that has the name already, as one
        whose card alone a person changed, and the project's own folder stay as they are: the card alone is written."""
        to = self._folder_named(name)
        if to == self._folder:
            return super().rename(name)
        if why := why_no_folder(name):
            raise ModuleNotMovable(self._folder, to, why)
        return self._moved(to)

    @mcp
    @agent_tool
    @persisted
    def move_under(self, parent: str) -> FolderNode:
        """Move this folder, with every module and every file in it, under parent, and answer it there.
        parent is a module's path on the graph or a folder's path from the project; empty moves it to the project's root.
        Each import of it and in it, each link, each dependency another module's card writes, the heading of each card in
        it, and each setting that names it is rewritten. Each line that still names the old place, such as a comment or a
        path in a JSON file, is named in mentions_left: look at each. Every change is worked out before the first is
        written, and a move is refused with every file as it was (*ModuleNotMovable*): under itself or a folder in it,
        where a folder of its name is, when an import cannot follow, and when a file of it changed on disk since it was
        read. A write that fails puts back what was moved."""
        return self._moved(self._folder_under(parent))

    def path_moved_to(self, edit: str, arguments: Mapping[str, Any]) -> str | None:
        """None for its move under a folder: the move names the folder by its path from the project, which gives a
        module no path on the graph before it is read there, and *ModuleMove* refuses a folder of its name where it goes.
        As any node's for every other edit."""
        if edit == "move_under":
            return None
        return super().path_moved_to(edit, arguments)

    def _moved(self, to: str) -> FolderNode:
        """The module or package once its folder is to, with each line that still names it where it was kept for the answer."""
        move = ModuleMove(self._graph_node.practice.reading, self._folder, to).checked()
        move.made(self._read_toward(to))
        self._mentions_left = move.mentions_left
        return self._standing_in(to)

    @classmethod
    def _moves_folder(cls, operation: str) -> bool:
        """Whether operation is the move or the rename of the folder here: a kind of module that has its own, as an
        aggregate does, moves and is renamed as that says."""
        return operation in (_MOVE_UNDER, _RENAME) and getattr(cls, operation) is getattr(FolderNode, operation)

    def _folder_named(self, name: str) -> str:
        """The folder this one is once called name: one of that name beside its own, or its own when that has the name
        already, in whatever spelling of the same words, and when it is the project's."""
        holder, _, named = self._folder.rpartition("/")
        return self._folder if named in ("", ".") or _is_same_name(named, name) else "/".join(each for each in (holder, name) if each)

    def _read_toward(self, folder: str) -> list[Path]:
        """The files the answer reads to find this node once it is in folder, such as the documents of the module it goes
        under: read with the files moved, they are linked once. Read after them, one document took as long as half the
        move. The other files of that module are left unread: 65 of them took two thirds of a move that changed 5."""
        reading = self._graph_node.practice.reading
        return [file for file in self.persisted_on.reads.files_toward(reading.practice.key, self._path_at(folder)) if not self.persisted_on.reads.has_read(file)]

    @property
    @data_field
    def mentions_left(self) -> list[str]:
        """After a move, a rename or a removal, each line that still names the folder where it was, left as it is, and after a move
        each line in it that counts folders up out of it: `docs/notes.json line 4`. Look at each. Empty after any other
        edit."""
        return self.__dict__.get("_mentions_left", [])

    @property
    @data_field
    def files_left(self) -> list[str]:
        """After a removal, each other file of the folder, which stays there. Empty after any other edit."""
        return self.__dict__.get("_files_left", [])

    @property
    def told_with_answer(self) -> dict[str, list[str]]:
        """What a move, a rename or a removal left to look at, told for each edit of a batch too."""
        left = {"mentions_left": self.mentions_left, "files_left": self.files_left}
        return {name: lines for name, lines in left.items() if lines}

    @property
    def _folder(self) -> str:
        """Its folder, by its path from the project."""
        return self._graph_node.source.file

    @property
    def _source_root_read(self) -> Path:
        return Path(self._graph_node.practice.reading.in_graph.source_root)

    def _folder_under(self, parent: str) -> str:
        """Where this folder goes under parent, a module's or a package's path on the graph or a folder's."""
        in_graph, name = self._graph_node.practice.reading.in_graph, PurePosixPath(self._folder).name
        named = parent.replace("\\", "/").strip("/")
        if not named or named == ".":
            return name
        held = {node.source.file for node in in_graph.nodes_at_path(named) if node.type in FOLDER_TYPES}
        if (self._source_root_read / named).is_dir():
            held.add(PurePosixPath(named).as_posix())
        if len(held) != 1:
            why = f"the path is that of {' and '.join(sorted(held))}; give the folder's path" if held else "there is no such module and no such folder"
            raise ModuleNotMovable(self._folder, named, why)
        return f"{held.pop()}/{name}"

    def _path_at(self, folder: str) -> str:
        """The path the graph gives this node once its folder is at folder: under the nearest folder above it that the
        graph holds."""
        in_graph = self._graph_node.practice.reading.in_graph
        held = {node.source.file: node.path for kind in FOLDER_TYPES for node in in_graph.nodes(kind)}
        above = next((held[each.as_posix()] for each in PurePosixPath(folder).parents if each.as_posix() in held), "")
        return "/".join(each for each in (above, self._graph_node.path.rpartition("/")[2]) if each)

    def _standing_in(self, folder: str) -> FolderNode:
        """The module or package the graph now reads from folder, which the edit just made or moved."""
        node = next(node for kind in FOLDER_TYPES for node in self._graph_node.practice.reading.in_graph.nodes(kind) if node.source.file == folder)
        self._added = node
        card = f"{folder}/{CONTEXT_FOLDER}/{CARD_NAME}" if node.type == _MODULE else folder
        return FolderNode.kinds_by_type[node.type].from_graph_node(node, node.practice, card)

    @classmethod
    def folder_of(cls, file: str) -> str | None:
        """The folder of the node its tools name by file; none for a file that names none."""
        return file

    @classmethod
    def moved_to_file(cls, change: NodeChange, graph: Graph, file: str) -> tuple[str, str] | None:
        """The file and the path a move or a rename of the folder gives its node: a file in the folder it left is at the
        same place in the folder it went to, and the path is the one the graph reads from there; none for a rename that
        wrote a module's card alone."""
        left = cls.folder_of(change.file) if cls._moves_folder(change.operation) else None
        to = cls._folder_after(left, change) if left is not None else None
        path = cls._path_read_from(to, change, graph) if to is not None else None
        if path is None:
            return None
        return (f"{to}{file[len(left):]}" if file == left or file.startswith(f"{left}/") else file), path

    @classmethod
    def _folder_after(cls, left: str, change: NodeChange) -> str | None:
        """The folder that change, a move or a rename, took the one at left to; none for a rename of its card alone."""
        holder, _, named = left.rpartition("/")
        if change.operation == _MOVE_UNDER:
            holder = change.arguments["parent"]
        elif _is_same_name(named, change.arguments["name"]):
            return None
        else:
            named = change.arguments["name"]
        return "/".join(each for each in (holder, named) if each)

    @classmethod
    def _path_read_from(cls, to: str, change: NodeChange, graph: Graph) -> str | None:
        """The path of the node the graph reads from to, the folder change took it to; none when nothing is there and no
        later change names it."""
        in_graph = graph.practices.of(cls.practice_class).reading.in_graph
        root = Path(in_graph.source_root)
        card = root / to / CONTEXT_FOLDER / CARD_NAME
        graph.reads.open_files([card] if card.is_file() else code_files_in(root / to)[:1])
        held = [(node.source.file, node.path) for kind in FOLDER_TYPES for node in in_graph.nodes(kind)]
        # The node is elsewhere by now when a later change moved it again, which names it where this one left it.
        named_later = [(cls.folder_of(later.file), later.node_path) for later in graph.changes.after(change.position)]
        return next((path for folder, path in (*held, *named_later) if folder == to), None)

    @property
    def _module_drawings(self) -> ModuleDrawings:
        return ModuleDrawings(self._graph_node)

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit: a move or a rename rewrites the code as it moves the folder, so code writes nothing of
        it after; a class added is in its code and on its card already; and no drawing draws a package."""
        if Format(format).is_code and (edit == _MOVE_UNDER or self._moves_folder(edit)):
            return EditWrite.NOTHING
        is_written = edit == _NEW_PACKAGE or (edit == _NEW_CLASS and format not in DRAWN_FORMATS)
        return EditWrite.NOTHING if is_written else super().writes_edit_in(format, edit)

    def _drawn_before(self, format: str, root: Path, operation: str) -> DrawnBefore | None:
        """What the drawing beside a module's card draws; before a move or a rename, of every module it shows."""
        drawn = self._drawn_in(format) if self._moves_folder(operation) else None
        return self._module_drawings.modules_before(drawn[0], format) if drawn is not None else super()._drawn_before(format, root, operation)

    def other_drawings_before(self, operation: str) -> dict[str, dict[str, DrawnBefore]]:
        """Before a move or a rename, what the drawing beside each model document of the folder draws."""
        return self._module_drawings.classes_before() if self._moves_folder(operation) else super().other_drawings_before(operation)

    def _drawn_moved_under(self, format: str, change: NodeChange) -> bool:
        return self._drawn_at_its_folder(format, change) if self._moves_folder(change.operation) else super()._drawn_moved_under(format, change)

    def _drawn_renamed(self, format: str, change: NodeChange) -> bool:
        return self._drawn_at_its_folder(format, change) if self._moves_folder(change.operation) else super()._drawn_renamed(format, change)

    def _drawn_at_its_folder(self, format: str, change: NodeChange) -> bool:
        """Draw a move or a rename of this folder in the modules drawing, and in the drawing beside each model document
        of its folder."""
        return self._module_drawings.drawn(format, change, self.folder_of(change.file) or change.file)

    def persist(self, change: NodeChange, made: Any, replaying: bool = False) -> Any:
        """Keep change and make it as every node does. A move is kept with the folder it names its parent by, so a change
        found again after the parent's path changed finds this node, and with the path the graph gives it there, which
        is not its folder's where the project keeps its code in `src/`: the change log follows the modules in it by that
        path. It answers the path the graph read there."""
        if change.operation == _MOVE_UNDER and self._moves_folder(_MOVE_UNDER) and not replaying:
            to = self._folder_under(change.arguments["parent"])
            change = replace(change, arguments={**change.arguments, "parent": to.rpartition("/")[0]}, new_path=self._path_at(to))
        self._mentions_left = self._files_left = []
        answer = super().persist(change, made, replaying)
        edited = self._edited
        if isinstance(edited, FolderNode):
            edited._mentions_left, edited._files_left = self._mentions_left, self._files_left
            if self._moves_folder(change.operation) and self._added is not None:
                edited._path_answered = self._added.path
        return answer
