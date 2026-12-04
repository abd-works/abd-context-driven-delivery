"""CDD architecture facts about practices, read once from each file while the overlay records its nodes; the rules read
them and open no file."""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from cdd_guidance.patterns.cdd_architecture import fact_names
from cdd_guidance.patterns.fact_file import FactFile

_PRACTICE_CLASS = re.compile(r"^class\s+\w+\((?:\w+\.)?PracticeGuidance\)", re.M)
_SECTION = re.compile(r"^## (.+?)\s*$", re.M)
# A call that reads a model's text itself: a model or map made bare and asked to parse, or any read of a folder of them.
_PARSER_CALL = re.compile(r"\b[A-Z]\w*(?:Map|Model)\(\)\.(?:parse|read_folder)\([^)\n]*\)|[\w.]*\.read_folder\([^)\n]*\)")
# The places a practice reads its own model: its graph reading, its model, and its formats; and the tests of them.
_READING_FOLDERS = frozenset({"model", "reading"})
_READING_SUFFIXES = ("_formats.py", "_spec.py", ".test.py")


class PracticeFile(FactFile):
    """The module of one practice, `<...>/practices/{practice}/{practice}.py` defining a *PracticeGuidance*, read once with
    the parts of the practice beside it: its document, its formats, its graph reading, and the node schema it declares.
    Any other file becomes no node."""

    def __init__(self, relative: str, text: str, root: Path) -> None:
        super().__init__(relative, text)
        self._path = PurePosixPath(relative)
        self._root = Path(root)

    @property
    def node_type(self) -> str:
        """ArchPractice for a practice's module; none for any other file."""
        path = self._path
        is_module = path.suffix == ".py" and path.parent.name == path.stem and path.parent.parent.name == "practices"
        return "ArchPractice" if is_module and _PRACTICE_CLASS.search(self._source.text) else ""

    @property
    def folder(self) -> PurePosixPath:
        return self._path.parent

    @property
    def document(self) -> str:
        """The practice's document, from the working copy's root, whether it is there or not."""
        return (self.folder / f"{self._path.stem}.md").as_posix()

    @property
    def parts(self) -> list[tuple[str, str, str]]:
        """(edge kind, node type, file from the root) for each part of the practice that is there, the document first."""
        stem = self._path.stem
        candidates = (
            ("describedBy", "ArchPracticeDocument", (f"{stem}.md",)),
            ("formats", "ArchPracticeFormats", (f"{stem}_formats.py",)),
            ("reading", "ArchPracticeReading", ("model/graph_reading.py", "reading/graph_reading.py")),
            ("declares", "ArchNodeSchema", ("model/schema.yaml",)),
        )
        found = []
        for kind, node_type, names in candidates:
            present = [(self.folder / name).as_posix() for name in names if (self._root / self.folder / name).is_file()]
            found.extend((kind, node_type, relative) for relative in present[:1])
        return found

    @property
    def facts(self) -> dict:
        """The document the practice names and the `## ` sections it holds, none when it is not there."""
        document = self._root / self.document
        sections = _SECTION.findall(document.read_text(encoding="utf-8", errors="replace")) if document.is_file() else None
        return {fact_names.DOCUMENT: self.document, fact_names.DOCUMENT_SECTIONS: sections}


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
