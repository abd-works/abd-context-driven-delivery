"""DeclaredNames. The names a story test calls on the lines an edit wrote, such as `and_` or `background`, declared where
its language needs them: imported from the step library, and, in TypeScript and JavaScript, a step's name taken by the
callback of the scenario that calls it."""

from __future__ import annotations

import re
from typing import Callable, Optional, Tuple

# The order a scenario's callback takes its steps in, as a story test is written.
_PHASES = ("given", "when", "then")
# A name of a list of names, such as an import's, and the name the file calls it by when it renames it.
_LISTED = re.compile(r"(?P<name>\w+)(?:(?:\s+as\s+|\s*:\s*)(?P<alias>\w+))?")


class DeclaredNames:
    """*DeclaredNames* is the text of a story test with each name the lines an edit wrote call, declared: ``text``. No
    line is added, so every node read from the file stays on its line. A name the file declares another way, a file
    that imports nothing from the step library, and a list it cannot read are left as they are. A language says how its
    calls (``_CALL``), the step library's import (``_LIBRARY``) and its other declarations (``_declared``) are
    written."""

    # A call at the start of a line, and its name.
    _CALL: "re.Pattern"
    # The import of the step library, and the names it lists.
    _LIBRARY: "re.Pattern"

    def __init__(self, text: str, first: int, last: int) -> None:
        """text is the story test's, first and last the lines the edit wrote, counted from 1."""
        self.text = text
        # Where each call of the lines written begins, counted back from the end of the text, which a name put in above
        # it does not move, and the name it calls.
        starts = [0]
        for line in text.splitlines(keepends=True):
            starts.append(starts[-1] + len(line))
        called = self._CALL.finditer(text, starts[first - 1], starts[min(last, len(starts) - 1)])
        self._called = [(len(text) - call.start("name"), call.group("name")) for call in called]
        self._declare()

    def _declare(self) -> None:
        for _, name in self._called:
            self._import(name)

    def _import(self, name: str) -> None:
        """Name name in the step library's import, in its place by the alphabet."""
        library = self._LIBRARY.search(self.text)
        if library is not None and not self._declared(name):
            self._list(library.span("names"), name, lambda listed: listed < name)

    def _declared(self, name: str) -> bool:
        """Whether the file declares name."""
        raise NotImplementedError(f"{type(self).__name__} must say how a name is declared")

    def _list(self, span: Tuple[int, int], name: str, goes_before: Callable[[str], bool]) -> None:
        """Put name in the list of names written over span, after the last one that goes before it, else first."""
        listed = list(_LISTED.finditer(_without_comments(self.text[slice(*span)])))
        before = [each for each in listed if goes_before(each.group("name"))]
        if before:
            self._put(span[0] + before[-1].end(), f", {name}")
        elif listed:
            self._put(span[0] + listed[0].start(), f"{name}, ")

    def _put(self, at: int, words: str) -> None:
        self.text = f"{self.text[:at]}{words}{self.text[at:]}"


class PythonDeclaredNames(DeclaredNames):
    """The names a Python story test calls: ``with and_("...")``, ``with background.each``."""

    _CALL = re.compile(r"^[^\S\n]*with[^\S\n]+(?P<name>story|scenario|background|given|when|then|and_|but_)\b", re.M)
    # Its names stand in brackets, over several lines, or on the import's own line.
    _LIBRARY = re.compile(r"^from[^\S\n]+(?:[\w.]*\.)?story_test[^\S\n]+import[^\S\n]*\(?(?P<names>(?<=\()[^)]*|[^#\n(]+)", re.M)

    def _declared(self, name: str) -> bool:
        """Whether an import names name, or every name of a module, or the file defines it or gives it a value."""
        imported = rf"^(?:from\s+\S+\s+)?import\b(?:[^\S\n]*\([^)]*|[^#\n]*)(?:\b{name}\b(?!\s+as\b)|\*)"
        return re.search(rf"{imported}|^(?:def|class)\s+{name}\b|^{name}\s*=", self.text, re.M) is not None


class BraceDeclaredNames(DeclaredNames):
    """The names a TypeScript or JavaScript story test calls: ``background("each", ...)``, imported from the step
    library, and ``then("...", ...)``, taken by the callback of the scenario or background around it."""

    _CALL = re.compile(r"^[^\S\n]*(?P<name>story|scenario|background|given|when|then)\(", re.M)
    _LIBRARY = re.compile(r"^import\s*\{(?P<names>[^}]*)\}\s*from\s*['\"][^'\"\n]*story-test(?:\.\w+)?['\"]", re.M)
    # A scenario's or a background's call down to the arrow of its callback, and the steps its callback takes; none for
    # a callback that takes them as one object.
    _CALLBACK = re.compile(
        r"^(?P<indent>[^\S\n]*)(?:scenario|background)\(\s*(?:(?P<q>['\"`])(?:\\.|(?!(?P=q)).)*(?P=q)\s*,\s*)?"
        r"(?:async\s*)?\((?P<taken>\s*(?:\{(?P<names>[^}]*)\}[^()]*)?)\)\s*=>",
        re.M,
    )

    def _declare(self) -> None:
        for back, name in self._called:
            if name in _PHASES:
                self._take(len(self.text) - back, name)
            else:
                self._import(name)

    def _take(self, at: int, name: str) -> None:
        """Have the callback around the step's call at at take name, in the order of the phases."""
        callback = None if self._declared(name) else self._callback_around(at)
        if callback is None:
            return
        if callback.group("names") is None:
            self.text = f"{self.text[:callback.start('taken')]}{{ {name} }}{self.text[callback.end('taken'):]}"
        elif name not in [each.group("name") for each in _LISTED.finditer(callback.group("names"))]:
            self._list(callback.span("names"), name, lambda listed: listed in _PHASES[:_PHASES.index(name)])

    def _callback_around(self, at: int) -> Optional["re.Match"]:
        """The callback of the scenario or background the call at at is written in: the nearest above it written less
        far in; none when that one's callback is not one it can read."""
        depth = at - (self.text.rfind("\n", 0, at) + 1)
        opened = [call for call in re.finditer(r"^([^\S\n]*)(?:scenario|background)\(", self.text[:at], re.M) if len(call.group(1)) < depth]
        return self._CALLBACK.match(self.text, opened[-1].start()) if opened else None

    def _declared(self, name: str) -> bool:
        """Whether an import or a declaration at the top of the file names name."""
        listed = rf"(?:import|const|let|var)\s*\{{[^}}]*\b{name}\b(?!\s*(?:as\b|:))[^}}]*\}}"
        return re.search(rf"^(?:{listed}|(?:export\s+)?(?:const|let|var|function)\s+{name}\b)", self.text, re.M) is not None


def _without_comments(names: str) -> str:
    """names with each comment among them written over with spaces, so every name keeps its place."""
    return re.sub(r"#[^\n]*|//[^\n]*|/\*.*?\*/", lambda comment: " " * len(comment.group()), names, flags=re.S)
