"""Second registries: a list, tuple, or dict a file assigns that names the same classes another file's collection
already names. Two registries of one set of classes drift, since a class added to one is missing from the other, and
a caller cannot tell which is the one the program trusts."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.reading.compared_reads import FactReads
from cdd_guidance.practices.clean_engineering.reading.folder_facts import folders_of, record_fact
from cdd_guidance.practices.clean_engineering.reading.kept_reads import KeptReads
from cdd_guidance.practices.source_code import CODE_LANGUAGES, BracketStructure

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes

    from cdd_guidance.practices.clean_engineering.reading.graph_reading import GraphReading
    from cdd_guidance.practices.clean_engineering.reading.production_classes import ProductionClasses

# The fact a folder keeps for each file of it whose collection names classes another file's collection names: the
# file, its collection and how many classes it names, the other file, its collection and its count, and the classes
# both name.
SECOND_REGISTRIES = "second_registries"
# The folder fact that lists each production file a folder holds, by its path from the source root.
_FILES_FACT = "imported_classes_by_file"
# A collection assigned to a name, at a module's top level or on an object: `RULES = (`, `self._kinds = [`,
# `export const KINDS = {`.
_ASSIGNED_COLLECTION = re.compile(
    r"^[ \t]*(?:export\s+)?(?:(?:const|let|var)\s+)?(?:self\.|this\.)?(?P<name>[A-Za-z_$][\w$]*)\s*(?::[^=\n]*)?=\s*(?P<open>[\[\(\{])",
    re.M,
)
_NAME = r"(?<![\w.$])[A-Z][\w$]*(?![\w$])"
# A capitalised name used as a value. A script object's key (`Epic: 'epic'`) is a label, so in a script it is left
# out; a Python dict keyed by classes is a registry, so there it counts.
_VALUE_NAME = {".py": re.compile(_NAME), "script": re.compile(_NAME + r"(?!\s*:)")}
_STRING = re.compile(r"""\"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`""")
# The lists a module exports its names by, which name what a file offers, not a registry it keeps.
_EXPORT_LISTS = frozenset({"__all__"})
_CLOSERS = {"[": "]", "(": ")", "{": "}"}
# A collection must name at least two classes to be a registry worth comparing.
_FEWEST_CLASSES_COMPARED = 2
_CODE_SUFFIXES = frozenset(suffix for language in CODE_LANGUAGES for suffix in language.suffixes)


class SecondRegistries:
    """Each production file's collections that name classes of the graph, compared across files; the folder of each
    file keeps the pairs its files take part in, with the classes they share (``second_registries``)."""

    # What it reads of the graph and writes there, so a refresh runs it again only when what it reads changed.
    reads = FactReads((SECOND_REGISTRIES,), types=frozenset({"Module", "Package"}), facts=frozenset({"imported_classes_by_file"}), texts=True, with_classes=True, for_rules=True)

    def __init__(self, in_graph: "PracticeNodes", classes: "ProductionClasses") -> None:
        self._test_code = in_graph.practice.reading.test_code
        self._root = Path(in_graph.source_root) if in_graph.source_root else None
        # The code files' texts, as the code index keeps them from one read to the next.
        self._kept_files = in_graph.practice.reading.code_index.kept_files if self._root is not None else None
        self._folders = folders_of(in_graph)
        self._class_names = {each.name for each in classes}
        # The collections each file assigns, as this run reads them, for the refreshes after it (``reads_text_as_before``).
        self._read = in_graph.practice.reading.collections_read

    @classmethod
    def reads_text_as_before(cls, reading: "GraphReading", files: "set[str]") -> bool:
        """Whether each of files, the code files a refresh read again, assigns the collections it assigned when these
        were last compared, so comparing the collections of every file again would find what it found. Test code's are
        never compared, and a module card or a model document assigns none."""
        if not reading.collections_read:
            return False
        kept, root = reading.code_index.kept_files, Path(reading.in_graph.source_root)
        texts = {file: kept.file(root / file) for file in files if Path(file).suffix in _CODE_SUFFIXES and not reading.test_code.is_test_code(file)}
        return all(file in reading.collections_read and text is not None and _KEPT_COLLECTIONS(text.text, file.endswith(".py")) == reading.collections_read[file] for file, text in texts.items())

    def record(self) -> None:
        self._read.clear()
        pairs = self._pairs([registry for folder in self._folders for file in self._files_of(folder) for registry in self._registries_in(file)])
        for folder in self._folders:
            record_fact(folder, SECOND_REGISTRIES, [pair for file in self._files_of(folder) for pair in pairs.get(file, [])])

    def _pairs(self, registries: list[tuple[str, str, set[str]]]) -> dict[str, list[list]]:
        """Each two collections in different files that name classes in common, by the file that sorts first."""
        pairs: dict[str, list[list]] = {}
        for index, (file, name, named) in enumerate(registries):
            for other_file, other_name, other_named in registries[index + 1 :]:
                shared = sorted(named & other_named)
                if other_file != file and len(shared) >= _FEWEST_CLASSES_COMPARED:
                    first, second = sorted([(file, name, len(named)), (other_file, other_name, len(other_named))])
                    pairs.setdefault(first[0], []).append([*first, *second, shared])
        return pairs

    def _files_of(self, folder: "Node") -> list[str]:
        held = folder.get_fact(_FILES_FACT) if folder.has_fact(_FILES_FACT) else {}
        return sorted(file for file in (held or {}) if not self._test_code.is_test_code(file))

    def _registries_in(self, file: str) -> list[tuple[str, str, set[str]]]:
        """Each collection the file assigns to a name, with the classes of the graph it names."""
        found: list[tuple[str, str, set[str]]] = []
        assigned = self._read[file] = _KEPT_COLLECTIONS(self._text_of(file), file.endswith(".py"))
        for name, values in assigned:
            named = set(values) & self._class_names
            if len(named) >= _FEWEST_CLASSES_COMPARED:
                found.append((file, name, named))
        return found

    def _text_of(self, file: str) -> str:
        """The file's text, as the code index keeps it, read again only when the file changed since; empty for a graph
        with no source root, or a file gone from it since the graph was saved."""
        kept = self._kept_files.file(self._root / file) if self._kept_files is not None else None
        return kept.text if kept is not None else ""


def _collections_in(text: str, python: bool) -> tuple[tuple[str, frozenset[str]], ...]:
    """Each collection text assigns to a name but a list a module exports its names by, with the capitalised names it
    holds as values: its strings, which may spell a class's name as a label, and a script object's keys are left out."""
    value_name = _VALUE_NAME[".py" if python else "script"]
    found: list[tuple[str, frozenset[str]]] = []
    for assigned in _ASSIGNED_COLLECTION.finditer(text):
        opened = assigned.start("open")
        closed = BracketStructure(text).closing_bracket(opened, text[opened], _CLOSERS[text[opened]])
        body = _STRING.sub('""', text[opened:closed]) if closed is not None else ""
        if assigned.group("name") not in _EXPORT_LISTS:
            found.append((assigned.group("name"), frozenset(value_name.findall(body))))
    return tuple(found)


# The collections each file assigns, kept by its text: a refresh compares the collections of every file again (#187).
_KEPT_COLLECTIONS: KeptReads[tuple[tuple[str, frozenset[str]], ...]] = KeptReads(_collections_in)
