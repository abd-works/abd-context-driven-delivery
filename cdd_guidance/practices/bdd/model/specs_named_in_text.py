"""The names the text of a spec file gives, found without reading the file into the graph: the spec, named by its file,
and each describe it opens at its top, its descriptions."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Iterator

from harness.graph.names_in_text import NameInText, names_found

from cdd_guidance.practices.source_code import PYTHON

# A describe opened at the start of a line. Of a Python spec, its name is string literals alone, one after the other,
# and a string that runs over lines is stopped at whole, so a describe inside it is none; each as a read of the file
# reads it.
_LITERAL = r"""[rRuU]?(?:"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')"""
_PYTHON = re.compile(
    r'"""[\s\S]*?"""' r"|'''[\s\S]*?'''"
    rf"|^with[ \t]+(?:description|describe)\(\s*(?P<name>{_LITERAL}(?:\s*{_LITERAL})*)\s*[,)]",
    re.MULTILINE,
)
_SCRIPT = re.compile(
    r"^(?:test\.)?describe(?:\.(?:serial|parallel|only|skip|fixme))?\s*\(\s*(?P<quote>['\"`])(?P<name>(?:\\.|(?!(?P=quote)).)*)(?P=quote)",
    re.MULTILINE,
)


def spec_names_in(file: Path, text: str) -> list[NameInText]:
    """The spec the text of file, a spec written in code, is, at its first line, then each describe at its top."""
    is_python = file.suffix.lower() in PYTHON.suffixes
    return [NameInText(file.stem, 1, "Spec"), *names_found(((name, start, "Description") for name, start in _described(text, is_python)), text)]


def _described(text: str, is_python: bool) -> Iterator[tuple[str, int]]:
    for found in (_PYTHON if is_python else _SCRIPT).finditer(text):
        if found["name"] is not None:
            yield ast.literal_eval(f"({found['name']})") if is_python else found["name"], found.start()
