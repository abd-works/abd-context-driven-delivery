"""The names a code file uses, found in its text without reading the file into the graph: each name it calls, each name it
writes after a dot, each name that starts with a capital, and each name in an import, the last with a ``/`` before it. A
name it writes only for a value of its own is none of them: that leaves 2 of the 69 files of this repository that write
`commits`, and a third of the memory every word takes."""

from __future__ import annotations

import re
import sys
from pathlib import PurePosixPath
from typing import AbstractSet

IMPORTED = "/"
_MEMBER = re.compile(r"\.([^\W\d][\w$]*)")
_CALLED = re.compile(r"\b([^\W\d][\w$]*+)\(")
_CAPITALIZED = re.compile(r"\b_*+[A-Z][\w$]*+")
# An import statement whole, over the lines its brackets hold, or the file a script requires.
_IMPORT = re.compile(r"^[ \t]*+(?:from|import|export)\b[^\n({]*+(?:\([^)]*\)|\{[^}]*\})?[^\n]*|\b(?:require|import)\(([^)\n]*)\)", re.MULTILINE)
_WORD = re.compile(r"[^\W\d][\w$]*")
_IMPORTS_ALL = re.compile(r"import\s*\*|\*\s*from\b|\*\s+as\b")


def names_used_in(text: str) -> frozenset[str]:
    """Each name the code in text uses, once."""
    found = {*_MEMBER.findall(text), *_CALLED.findall(text), *_CAPITALIZED.findall(text)}
    for statement in _IMPORT.finditer(text):
        found.update(f"{IMPORTED}{word}" for word in _WORD.findall(statement.group()))
        # An import of everything a module holds, which may bring in any name.
        if _IMPORTS_ALL.search(statement.group()):
            found.add(f"{IMPORTED}*")
    return frozenset(map(sys.intern, found))


def may_import(used: AbstractSet[str], file: str, folder: str) -> bool:
    """Whether file, whose code uses used, may import from folder, both named from the source root: its imports name each
    part of folder below the folder that holds both, as an import relative to the file does."""
    parts, above = PurePosixPath(folder).parts, PurePosixPath(file).parent.parts
    shared = next((at for at, (one, other) in enumerate(zip(parts, above)) if one != other), min(len(parts), len(above)))
    return shared < len(parts) and all(f"{IMPORTED}{part}" in used for part in parts[shared:])
