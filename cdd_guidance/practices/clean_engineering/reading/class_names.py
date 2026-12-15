"""The names of classes the text of a file gives, found without reading the file into the graph: the classes, interfaces
and enums a code file declares at its top level, with the holder of its functions when it declares any there, and the
classes a model document cards. A class inside a string or a comment is none of them."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterator

from harness.graph.names_in_text import NameInText, names_found

from cdd_guidance.practices.clean_engineering.model.base_class_model import MODEL_DOCUMENT_ENDING, MODULE_FUNCTION_HOLDER
from cdd_guidance.practices.source_code import PYTHON

# What a search of a code file stops at, so a class inside a string that runs over lines is none: each such string or
# comment whole, else a class (``name``) or a function (``function``) declared at the start of a line.
_PYTHON = re.compile(
    r'"""[\s\S]*?"""' r"|'''[\s\S]*?'''"
    r"|^class[ \t]+(?P<name>\w+)"
    r"|^(?:async[ \t]+)?(?P<function>def)[ \t]+\w",
    re.MULTILINE,
)
_SCRIPT = re.compile(
    r"`(?:\\.|[^`\\])*`|/\*[\s\S]*?\*/"
    r"|^(?:export[ \t]+)?(?:default[ \t]+)?(?:declare[ \t]+)?(?:abstract[ \t]+)?(?:const[ \t]+(?=enum\b))?(?:class|interface|enum)[ \t]+(?P<name>[A-Za-z_$][\w$]*)"
    r"|^(?:export[ \t]+)?(?:default[ \t]+)?(?:async[ \t]+)?(?P<function>function\b)"
    r"|^(?:export[ \t]+)?const[ \t]+\w+(?:[ \t]*:[^=\n]*(?:=>[^=\n]*)?)?[ \t]*=[ \t]*(?:async[ \t]*)?(?P<arrow>\(|function\b|\w+[ \t]*=>)",
    re.MULTILINE,
)
# A heading of a model document whose section, up to the next heading, holds the line above a card's members: the
# heading's first word names the class, its stereotypes and bold or code marks left out.
_CARD = re.compile(
    r"^#{1,6}[ \t]+[^A-Za-z_$\n]*(?:<<[^>\n]*>>[^A-Za-z_$\n]*)?(?P<name>[A-Za-z_$][\w$]*)[^\n]*\n"
    r"(?:(?!#{1,6}[ \t])[^\n]*\n)*?-{6,}[ \t]*$",
    re.MULTILINE,
)
_CLASS = "OoadClass"


def class_names_in(file: Path, text: str) -> list[NameInText]:
    """The classes the text of file, a code file or a model document, names, each once, where it names it first."""
    found: dict[str, int] = {}
    for name, start in _cards(text) if file.name.endswith(MODEL_DOCUMENT_ENDING) else _declared(text, file.suffix.lower() in PYTHON.suffixes):
        found.setdefault(name, start)
    return names_found(((name, start, _CLASS) for name, start in found.items()), text)


def _cards(text: str) -> Iterator[tuple[str, int]]:
    for card in _CARD.finditer(text):
        yield card["name"], card.start()


def _declared(text: str, is_python: bool) -> Iterator[tuple[str, int]]:
    for found in (_PYTHON if is_python else _SCRIPT).finditer(text):
        if found["name"]:
            yield found["name"], found.start()
        elif found["function"] or (not is_python and found["arrow"]):
            yield MODULE_FUNCTION_HOLDER, found.start()
