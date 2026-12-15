"""NewClass. A class added to a module or a package (``module.new_class``): declared in a code file of its folder, new or
there already, and described on the model document nearest above it (card 1e5640d04bbb)."""

from __future__ import annotations

import keyword
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from harness.annotations.name import Name
from harness.graph.file_lines import long_path
from harness.markdown.format import Format

from cdd_guidance.practices.clean_engineering.model.moved_cards import document_describing
from cdd_guidance.practices.clean_engineering.model.package_files import code_files_in, language_near, language_of

if TYPE_CHECKING:
    from harness.graph.graph import Node

# How each language names a file for the one class in it: `cart_line.py`, `cart-line.ts`. A class of any other language
# is added beside another, since its file opens with a package or a namespace no folder says.
_FILE_NAMED = {"python": lambda name: f"{Name(name).snake}.py", "typescript": lambda name: f"{Name(name).kebab}.ts", "javascript": lambda name: f"{Name(name).kebab}.js"}
# The heading of a class's card in a document that has no card to write it like.
_FIRST_CARD = "## Class"


class ClassNotAddable(ValueError):
    """A class was asked for where none can be added; nothing is written. It names the class, the folder and why."""

    def __init__(self, name: str, folder: str, why: str) -> None:
        super().__init__(f"no class {name} can be added to {folder}: {why}")


class NewClass:
    """The class called name, described by description, that goes in the folder of node, a module or a package: in
    code_file, a file of the folder by its name or by its path from the project, else in one named for the class."""

    def __init__(self, node: "Node", name: str, description: str, code_file: str) -> None:
        self._reading, self._folder = node.practice.reading, node.source.file
        self._formats = node.practice.formats
        self._texts = self._reading.graph.file_texts
        self._root = Path(self._reading.in_graph.source_root)
        self._name, self._description, self._asked = name.strip(), description, code_file.replace("\\", "/").strip()
        # The code file it goes in, empty for a module no code is near; and the model document that describes the folder.
        self.code_file = ""
        self.document = document_describing(self._root, self._folder)
        self._is_carded = False

    def checked(self) -> "NewClass":
        """This class, once nothing refuses it (*ClassNotAddable*): a name that is no class's or that a class of the
        folder has, a file that is no code file of the folder, and a folder with nowhere to write it."""
        why = self._why_not_named() or self._why_not_in_file()
        if not why:
            self._is_carded = self.document is not None and self._cards_by_name() is not None
            if not self.code_file and (self.document is None or self._is_carded):
                why = f"{self.document} describes it already, and " if self._is_carded else "no model document describes the folder, and "
                why += "no code is near it, so nothing says in which language to declare it; name its file in code_file"
        if why:
            raise ClassNotAddable(self._name, self._folder, why)
        return self

    def made(self) -> "Node":
        """Write its declaration at the end of its code file, and its card at the end of the document unless it is there
        already, then have the graph read both; answer its node. Refused when the file cannot be read with it
        (*ClassNotAddable*)."""
        if self.code_file:
            self._put_at_end(self.code_file, self._declaration)
        if self.document is not None and not self._is_carded:
            self._put_at_end(self.document, ["", *self._card])
        self._texts.write_held()
        # Read with the code, a card that was there already and the class it describes are one node.
        self._reading.graph.reads.refresh([str(self._root / file) for file in (self.code_file, self.document) if file], apart=False, checks=False)
        at = self.code_file or self.document
        node = next((node for node in self._classes_in(at) if node.name == self._name), None)
        if node is None:
            # The edit fails, which puts each file back as it was.
            raise ClassNotAddable(self._name, self._folder, f"{at} cannot be read, so the graph finds no class in it; mend it first")
        return node

    def _classes_in(self, file: str) -> Iterator["Node"]:
        """Each class the graph holds that file declares or describes."""
        return (node for node in self._reading.in_graph.nodes(self._reading.class_node_type) if any(place.file == file for place in node.places.values()))

    def _why_not_named(self) -> str:
        if not self._name.isidentifier() or keyword.iskeyword(self._name):
            return f"{self._name} is no class's name; give one of letters, digits and _, no word of a language's own"
        # The readings read this model, so they are imported once it is.
        from cdd_guidance.practices.clean_engineering.reading.folder_files import declaring

        there = declaring(code_files_in(self._root / self._folder), {Name(self._name).kebab})
        return f"{self._relative(there[0])} declares it already" if there else ""

    def _why_not_in_file(self) -> str:
        """Why it cannot go in the file asked for, or in one named for it; empty when it can."""
        language = language_of(self._asked) if self._asked else language_near(self._root, self._folder)
        if self._asked and not language:
            return f"{self._asked} is no code file"
        if language and language not in _FILE_NAMED:
            return f"its code is {language}, whose files open with more than a class; add it beside another, with ooad-class.new_class_after"
        self.code_file = self._file_named(self._asked or (_FILE_NAMED[language](self._name) if language else ""))
        if self.code_file and PurePosixPath(self.code_file).parent != PurePosixPath(self._folder):
            return f"{self.code_file} is no file of {self._folder}; add it to the module or package of that folder"
        return ""

    def _file_named(self, named: str) -> str:
        """The file named, by its name in the folder or its path from the project, by that path; empty for none."""
        return named if "/" in named or not named else (PurePosixPath(self._folder) / named).as_posix()

    def _cards_by_name(self) -> str | None:
        """The heading of the card the document has of a class of the name; none when it has none."""
        from cdd_guidance.practices.clean_engineering.reading.folder_files import card_headings

        return next((heading for heading, name in card_headings("".join(self._held(self.document))) if name == self._name), None)

    @property
    def _declaration(self) -> list[str]:
        language = language_of(self.code_file)
        adapter = self._formats.adapter_class(language)
        like = adapter.module_type.class_type(self._name, 1)
        # A script's class is exported, or no other file could import it.
        like.exported = "" if language == "python" else "export"
        declared = like.declared_beside(self._name, self._description, adapter)
        if "".join(self._held(self.code_file)).strip():
            return declared
        return declared[next(at for at, line in enumerate(declared) if line.strip()):]

    @property
    def _card(self) -> list[str]:
        """Its card, its heading written as the last card of the document's is."""
        from cdd_guidance.practices.clean_engineering.reading.folder_files import card_headings

        markdown = self._formats.adapter_class("markdown").module_type.class_type
        classes = {node.name for node in self._classes_in(self.document)}
        like = [heading for heading, name in card_headings("".join(self._held(self.document))) if name in classes]
        return markdown(self._name, 1, intent=self._description.strip()).card_beside(like[-1] if like else _FIRST_CARD)

    def _held(self, file: str) -> list[str]:
        """The lines of file as the graph keeps them; none for a file that is not there."""
        return list(self._texts.of(self._root / file)) if long_path(self._root / file).is_file() else []

    def _put_at_end(self, file: str, lines: list[str]) -> None:
        """Write lines at the end of file, after what it holds."""
        held = "".join(self._held(file))
        ending = "\r\n" if "\r\n" in held else "\n"
        before = held.rstrip() + ending if held.strip() else ""
        self._texts.write(self._root / file, f"{before}{ending.join(lines).rstrip()}{ending}".splitlines(keepends=True))

    def _relative(self, file: Path) -> str:
        return file.relative_to(self._root).as_posix()
