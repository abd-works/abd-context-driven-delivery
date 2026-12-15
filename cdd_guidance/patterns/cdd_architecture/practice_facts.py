"""CDD architecture facts about practices, read once from each file while the overlay records its nodes; the rules read
them and open no file."""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from harness.graph.file_lines import text_at

from cdd_guidance.patterns.cdd_architecture import fact_names
from cdd_guidance.patterns.fact_file import FactFile

_PRACTICE_CLASS = re.compile(r"^class\s+\w+\((?:\w+\.)?PracticeGuidance\)", re.M)
_SECTION = re.compile(r"^## (.+?)\s*$", re.M)
# A class line naming the one class it subclasses (``class AgentBdd(Bdd):``), and the import that names that class's module.
_SUBCLASS = re.compile(r"^class\s+\w+\((\w+)\)", re.M)
_IMPORT = r"^from\s+([\w.]+)\s+import\s+[^\n]*\b{name}\b"
# A call that reads a model's text itself: a model or map made bare and asked to parse, or any read of a folder of them.
_PARSER_CALL = re.compile(r"\b[A-Z]\w*(?:Map|Model)\(\)\.(?:parse|read_folder)\([^)\n]*\)|[\w.]*\.read_folder\([^)\n]*\)")
# The places a practice reads its own model: its graph reading, its model, and its formats; and the tests of them.
_READING_FOLDERS = frozenset({"model", "reading"})
_READING_SUFFIXES = ("_formats.py", "_spec.py", ".test.py")


def sits_where_a_practice_module_sits(path: PurePosixPath) -> bool:
    """Whether the file at path, from the working copy's root, sits where a practice's module sits,
    `<...>/practices/{practice}/{practice}.py`."""
    return path.suffix == ".py" and path.parent.name == path.stem and path.parent.parent.name == "practices"


class PracticeFile(FactFile):
    """The module of one practice, `<...>/practices/{practice}/{practice}.py` defining a *PracticeGuidance*, read once with
    the parts of the practice beside it: its document, its formats, its graph reading, and the node schema it declares,
    and the practice it builds on, the practice whose class its class subclasses, whose fidelities it works at. Any other
    file becomes no node."""

    def __init__(self, relative: str, text: str, root: Path) -> None:
        super().__init__(relative, text)
        self._path = PurePosixPath(relative)
        self._root = Path(root)

    @property
    def node_type(self) -> str:
        """ArchPractice for a practice's module; none for any other file."""
        return "ArchPractice" if self.is_module and (_PRACTICE_CLASS.search(self._source.text) or self.base_module) else ""

    @property
    def is_module(self) -> bool:
        """Whether the file sits where a practice's module sits, `<...>/practices/{practice}/{practice}.py`, which its
        path alone says."""
        return sits_where_a_practice_module_sits(self._path)

    @property
    def folder(self) -> PurePosixPath:
        return self._path.parent

    @property
    def document(self) -> str:
        """The practice's document, from the working copy's root, whether it is there or not."""
        return (self.folder / f"{self._path.stem}.md").as_posix()

    @property
    def parts(self) -> list[tuple[str, str, str]]:
        """(edge kind, node type, file from the root) for each part of the practice that is there, the document first.
        A practice that builds on another and has no formats, reading, or schema of its own uses that practice's, and
        links to it last."""
        stem = self._path.stem
        candidates = (
            ("describedBy", "ArchPracticeDocument", (f"{stem}.md",)),
            ("formats", "ArchPracticeFormats", (f"{stem}_formats.py",)),
            ("reading", "ArchPracticeReading", ("model/graph_reading.py", "reading/graph_reading.py")),
            ("declares", "ArchNodeSchema", ("model/schema.yaml",)),
        )
        base = self.base_module
        base_folder = PurePosixPath(base).parent if base else None
        found = []
        for kind, node_type, names in candidates:
            present = [(self.folder / name).as_posix() for name in names if (self._root / self.folder / name).is_file()]
            if not present and base_folder is not None and kind != "describedBy":
                # A practice that builds on another reads and writes through that practice's formats, reading and schema.
                base_names = [name.replace(stem, base_folder.name, 1) if name.startswith(stem) else name for name in names]
                present = [(base_folder / name).as_posix() for name in base_names if (self._root / base_folder / name).is_file()]
            found.extend((kind, node_type, relative) for relative in present[:1])
        if base:
            found.append(("buildsOn", "ArchPractice", base))
        return found

    @property
    def base_module(self) -> str:
        """The module of the practice this one builds on, from the working copy's root: the practice module, there in the
        working copy, that the import of the class its class subclasses names; none for a practice that subclasses no
        other practice."""
        for base in _SUBCLASS.findall(self._source.text):
            imported = re.search(_IMPORT.format(name=re.escape(base)), self._source.text, re.M)
            module = PurePosixPath(f"{imported.group(1).replace('.', '/')}.py") if imported else None
            if module and module.parent.name == module.stem and module.parent.parent.name == "practices" and (self._root / module).is_file():
                return module.as_posix()
        return ""

    @property
    def facts(self) -> dict:
        """The document the practice names and the `## ` sections it holds, none when it is not there; and for a practice
        that builds on another, that practice's document and its sections, where its fidelities are."""
        facts = {fact_names.DOCUMENT: self.document, fact_names.DOCUMENT_SECTIONS: self._sections_of(self.document)}
        base = self.base_module
        if base:
            base_document = PurePosixPath(base).with_suffix(".md").as_posix()
            facts[fact_names.BASE_DOCUMENT] = base_document
            facts[fact_names.BASE_DOCUMENT_SECTIONS] = self._sections_of(base_document)
        return facts

    def _sections_of(self, relative: str) -> list[str] | None:
        document = self._root / relative
        return _SECTION.findall(text_at(document, errors="replace")) if document.is_file() else None


class ModelParseFile(FactFile):
    """A Python file outside every practice's reading, model, and formats that reads a model's text itself, such as a view
    that parses the story map, which the knowledge graph has already read. Any other file becomes no node."""

    def __init__(self, relative: str, text: str) -> None:
        super().__init__(relative, text)
        self._path = PurePosixPath(relative)

    @property
    def node_type(self) -> str:
        return "ArchModelParse" if self._outside_the_readings() and self._calls() else ""

    @property
    def facts(self) -> dict:
        return {fact_names.PARSER_CALLS: self._calls()}

    def _outside_the_readings(self) -> bool:
        path = self._path
        if path.suffix != ".py" or path.name.endswith(_READING_SUFFIXES):
            return False
        return not _READING_FOLDERS & set(path.parts[:-1])

    def _calls(self) -> list[list]:
        return self._source.hits(_PARSER_CALL)
