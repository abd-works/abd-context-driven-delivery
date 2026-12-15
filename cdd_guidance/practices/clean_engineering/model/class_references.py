"""ClassReferences. The lines of other code that name a class or one of its members, which a rename of either writes the
new name on: each import of the class, by the file it is declared in and every file that imports it from there, and
each line that calls or reads a member, as the knowledge graph's edges to the member keep it (``named_on``)
(card 971e99fb3a85)."""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Iterable

from cdd_guidance.practices.clean_engineering.reading.folder_facts import folders_of
from cdd_guidance.practices.source_code import ClassReference, ScriptImports
from harness.graph.named_lines import NamedLines
from harness.markdown.format import Format

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
    from harness.graph.graph import Node

# The facts a read of the code keeps of what each production file imports: on each folder, by file, and on the
# practice's root, for a file in no folder read, by file with the module that holds it.
_IMPORTED_BY_FILE = "imported_classes_by_file"
_IMPORTED_OUTSIDE = "imported_classes_outside"


class ClassReferences:
    """The lines of other code that name oclass, a class standing on its node of the knowledge graph, or one of its
    members."""

    def __init__(self, oclass: "OoadClass") -> None:
        self._class = oclass
        self._node = oclass._graph_node

    ## the class's imports

    def renamed(self, format: str, old: str, new: str) -> None:
        """Write new in place of old, the class's name, on each line of format's code that names it, as the graph's
        edges to it keep them (``PersistentNode.code_references_in``), and on each import of it: in every file that
        imports it from the file declaring it, or from a file that imports it in turn, as the read of the code keeps
        each production file's imports, and in each file those edges name, such as a spec, whose imports bring it in;
        then have the graph read again each other file written (``_read_again``)."""
        named = self._class.code_references_in(format)
        declared = self._declared_in(format)
        if declared is not None:
            for file in self._importers(old, declared, named):
                named.setdefault(self._root / file, set()).update(self._import_lines(file, old))
        before = self._texts_of(named)
        NamedLines(self._texts).renamed_on({file: numbers for file, numbers in named.items() if numbers}, old, new)
        self._read_again(before)

    def _declared_in(self, format: str) -> str | None:
        """The file of format's code that declares the class, by its path from the project; none when none does."""
        place = self._node.places.get(format)
        return place.file if place is not None and Format(format).is_code else None

    def _importers(self, old: str, declared: str, named: dict[Path, set[int]]) -> list[str]:
        """Each file whose imports bring in old from declared, or from another such file, which may pass it on: those
        the read kept the imports of, and of the files named, those whose text imports it."""
        kept = self._kept_imports(old)
        for file in named:
            relative = file.relative_to(self._root).as_posix()
            if relative not in kept:
                kept[relative] = [each for each in ScriptImports("\n".join(self._texts.of(file))).class_references(file, self._root) if each.name == old]
        suffix = PurePosixPath(declared).suffix
        bringing, found = {declared}, True
        while found:
            found = False
            for file, references in kept.items():
                if file not in bringing and PurePosixPath(file).suffix == suffix and any(bringing.intersection(each.files()) for each in references):
                    bringing.add(file)
                    found = True
        return sorted(bringing - {declared})

    def _kept_imports(self, old: str) -> dict[str, list[ClassReference]]:
        """The imports called old each production file brings in, as the read of the code keeps them, by file."""
        in_graph = self._node.practice.reading.in_graph
        kept: dict[str, list[ClassReference]] = {}
        for folder in folders_of(in_graph):
            by_file = folder.get_fact(_IMPORTED_BY_FILE) if folder.has_fact(_IMPORTED_BY_FILE) else {}
            for file, references in (by_file or {}).items():
                kept[file] = _called(references, old)
        root = in_graph.root
        outside = root.get_fact(_IMPORTED_OUTSIDE) if root is not None and root.has_fact(_IMPORTED_OUTSIDE) else {}
        for file, held in (outside or {}).items():
            kept.setdefault(file, _called(held.get("classes", []), old))
        return {file: references for file, references in kept.items() if references}

    def _import_lines(self, file: str, old: str) -> list[int]:
        """The lines, counted from 1, of file's import statements that name old."""
        return ScriptImports("\n".join(self._texts.of(self._root / file))).lines_importing(old, Path(file))

    ## a member's callers

    def callers_of(self, member: "Node") -> dict[Path, set[int]]:
        """The lines of code that call or read member, one of the class's members, by file: each line a graph's edge to
        it, from any practice, keeps (``named_on``), in a file of a language that declares the class."""
        suffixes = {Format(format).extension for format in self._node.places if Format(format).is_code}
        found: dict[Path, set[int]] = {}
        for practice in self._class.persisted_on.practices.opened.values():
            for edge in practice.reading.in_graph.edge_index.reaching(member):
                parent = edge.parent
                if edge.named_on and parent.source is not None and PurePosixPath(parent.source.file).suffix in suffixes:
                    found.setdefault(self._root / parent.source.file, set()).update(int(line) for line in edge.named_on)
        return found

    def callers_renamed(self, callers: dict[Path, set[int]], old: str, new: str) -> None:
        """Write new in place of old where each line of callers reaches it on an object, `.old`, every other character
        of every file as it was; then have the graph read again each other file written (``_read_again``)."""
        reached = re.compile(rf"(?<=\.){re.escape(old)}(?![\w$])")
        before = self._texts_of(callers)
        for file, numbers in callers.items():
            held = self._texts.of(file)
            after = [reached.sub(new, line) if number in numbers else line for number, line in enumerate(held, 1)]
            if after != held:
                self._texts.write(file, after)
        self._read_again(before)

    ## the graph read again

    def _texts_of(self, files: Iterable[Path]) -> dict[Path, list[str]]:
        """The text the graph keeps of each of files, other than the one declaring the class, which the graph takes the
        edit of itself."""
        own = {self._root / place.file for place in self._node.places.values()}
        return {file: list(self._texts.of(file)) for file in files if file not in own}

    def _read_again(self, before: dict[Path, list[str]]) -> None:
        """Have the graph read again each file whose text changed from before, so it holds what a read of it gives."""
        changed = [file for file, text in before.items() if self._texts.of(file) != text]
        if changed:
            self._texts.write_held()
            self._class.persisted_on.reads.refresh([str(file) for file in changed], apart=False, checks=False)

    @property
    def _texts(self):
        return self._class.persisted_on.file_texts

    @property
    def _root(self) -> Path:
        return self._class._source_root


def _called(references: Iterable, name: str) -> list[ClassReference]:
    """The references, each kept as a pair of the module and the name, that bring in name."""
    return [ClassReference(*each) for each in references if ClassReference(*each).name == name]
