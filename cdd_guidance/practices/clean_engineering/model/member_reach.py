"""MemberReach. Which files of the code may name one class's member on an object of it, by their text alone, so a rename
of a common name reads those and not every file that writes the word: `.group` is on 260 files of this repository, nearly
all of them asking a match of a regular expression, and reading each took over a minute (card e8ba6f4fecb3)."""

from __future__ import annotations

import re
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from cdd_guidance.practices.clean_engineering.model.base_class_model import UnreadableSource
from cdd_guidance.practices.clean_engineering.model.code_names import CodeNames, CodePlace
from cdd_guidance.practices.clean_engineering.model.python.typing_names import ITSELF

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.class_references import ClassReferences


class MemberReach:
    """The files that may name member on an object of one of classes, the one that declares it and each it is shared
    with, by their names. names_in gives what a file's code names."""

    def __init__(self, references: "ClassReferences", member: str, classes: set[str], names_in: Callable[[Path], CodeNames]) -> None:
        self._references = references
        self._member = member
        self._classes = classes
        self._named = re.compile(rf"(?<![\w$])(?:{'|'.join(map(re.escape, sorted(classes)))})(?![\w$])")
        self._names_in = names_in

    def is_in(self, file: Path) -> bool:
        """Whether the code of file names the member on an object that may be of the classes. One that cannot be read is
        told when it is asked what it names."""
        try:
            return any(self.is_at(file, place) for place in self._names_in(file).members_named(self._member))
        except UnreadableSource:
            return True

    def is_at(self, file: Path, place: CodePlace) -> bool:
        """Whether the object file names the member on at place may be of the classes: one it calls, or reads from an
        object, by a name the code gives such an object, or the object itself in a file that names a class of them."""
        typing = self._names_in(file).names_typing(place, self._member)
        return not typing.isdisjoint(self._giving) or not typing.isdisjoint(ITSELF) and self._named.search(self._references.text_of(file)) is not None

    @cached_property
    def _giving(self) -> set[str]:
        """The classes, and each name of the code a file says is of one: a function that answers one, and a field or a
        constant that holds one."""
        giving = set(self._classes)
        # The files the graph's names say name one of the classes, of which those whose text writes one.
        for file in self._references.files_using(*self._classes):
            if self._named.search(self._references.text_of(file)):
                try:
                    giving |= self._names_in(file).names_given(self._classes)
                except UnreadableSource:
                    continue
        return giving
