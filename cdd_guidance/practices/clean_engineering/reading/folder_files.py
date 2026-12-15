"""The files a folder of the code holds that a read of what it holds, or of one class in it, asks for: its own source
files, the model documents in its ``.context`` that card its classes, and of its own files those that declare a class
at one path."""

from __future__ import annotations

import re
from pathlib import Path

from harness.annotations.name import Name
from harness.graph.file_lines import searched_text

from cdd_guidance.practices.clean_engineering.model.base_class_model import MODEL_DOCUMENT_ENDING

# A class, interface, enum or type alias a line of Python, TypeScript or JavaScript declares, by its name.
_DECLARED_TYPE = re.compile(r"^[ \t]*(?:export[ \t]+)?(?:default[ \t]+)?(?:abstract[ \t]+)?(?:declare[ \t]+)?(?:class|interface|enum|type)[ \t]+([A-Za-z_$][\w$]*)", re.MULTILINE)

# A heading of a model document, by the name it gives a class card.
_CARD = re.compile(r"^#{1,6}[ \t]+\W*([A-Za-z_$][\w$]*)", re.MULTILINE)


class FolderFiles:
    """The files of one folder of the code, read in the languages of suffixes."""

    def __init__(self, folder: Path, suffixes: "frozenset[str] | set[str]") -> None:
        self._folder = folder
        self._suffixes = suffixes

    def own(self) -> list[Path]:
        """Each source file directly in the folder."""
        folder = self._folder
        return [path for path in folder.iterdir() if path.is_file() and path.suffix.lower() in self._suffixes] if folder.is_dir() else []

    def described(self) -> list[Path]:
        """Each model document in the folder's ``.context``, which cards the classes of the code under it."""
        kept = self._folder / ".context"
        return [path for path in kept.iterdir() if path.name.endswith(MODEL_DOCUMENT_ENDING)] if kept.is_dir() else []

    def declaring(self, part: str) -> list[Path]:
        """Each of the folder's own files whose text declares a type at part, the last part of a class's path, the kebab
        case of its name. Only the text is searched, never parsed, so a class is found among hundreds of files in a few
        hundredths of a second; reading them all to find it took 25 s on harness/graph. The read of each file found
        joins the class by its path, as every read does."""
        return declaring(self.own(), {part})

    def cards(self, part: str) -> bool:
        """Whether a model document of the folder cards a class at part, the last part of a class's path."""
        return any(Name(name).kebab == part for path in self.described() for name in _CARD.findall(_text_of(path)))


def card_headings(text: str) -> list[tuple[str, str]]:
    """Each heading of text, a model document, that names a class, with the name it gives."""
    return [(found[0], found[1]) for found in _CARD.finditer(text)]


def declaring(files: list[Path], parts: set[str]) -> list[Path]:
    """Those of files whose text declares a type at one of parts, each the last part of a class's path."""
    return [path for path in files if not parts.isdisjoint(Name(name).kebab for name in _DECLARED_TYPE.findall(_text_of(path)))]


def _text_of(path: Path) -> str:
    """The text of path; a file that does not decode is searched as far as it reads, since it declares no class a read
    of it could join."""
    return searched_text(path)
