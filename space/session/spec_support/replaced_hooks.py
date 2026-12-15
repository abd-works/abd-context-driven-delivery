"""ReplacedHooks. The hooks of a repository's spec files that Mamba never runs: Mamba makes each hook of a describe or a
context a method named for its kind (``before_all``), so a second hook of one kind in the same group replaces the first,
and only the last runs. A spec given a second ``before.all`` to take its folders, or a second ``after.all`` to remove
them, lost the hook that made its project or closed it, and nothing failed (card 668e0259fb4f). Merge the two into one
hook instead.

Read from the files git tracks, as they are on disk, by their lines: a group's hooks are the ``with before.*`` and
``with after.*`` lines one indent under the ``with`` line that opens it, outside any multi-line string: a spec that holds
example specs in its strings (as ``replaced_hooks_spec.py`` does) is not read for the hooks written in them."""

from __future__ import annotations

import io
import re
import subprocess
import tokenize
from pathlib import Path

from space.session.spec_support.spec_folders import SpecFilesUnsearchable

# A hook as Mamba writes one: `with before.all:`, `with after.each:`.
_HOOK = re.compile(r"^(?P<indent>\s*)with (?P<kind>(?:before|after)\.(?:all|each))\s*:")
# A line that opens a group or a hook: any `with` statement.
_WITH = re.compile(r"^(?P<indent>\s*)with\s")

# The files Mamba runs: the specs and the story tests.
_SPEC_FILES = ("*_spec.py", "*.test.py")
_LEFT_OUT = (":!.retired/*", ":!.sessions/*", ":!.claude/*")


class ReplacedHooks:
    """The hooks of the spec files of the repository at root that a later hook of the same kind in the same group
    replaces."""

    def __init__(self, root: Path) -> None:
        self._root = root

    def hooks(self) -> list[str]:
        """Each such hook, as `<file from root>:<line> <kind>`, in order."""
        found = []
        for name in self._files_with_hooks():
            text = (self._root / name).read_text(encoding="utf-8")
            found.extend(f"{name}:{line} {kind}" for line, kind in _replaced_in(text))
        return found

    def _files_with_hooks(self) -> list[str]:
        """The spec files that write a hook at all, from root, in order."""
        listed = subprocess.run(
            ["git", "grep", "-l", "-E", r"with (before|after)\.(all|each)", "--", *_SPEC_FILES, *_LEFT_OUT],
            cwd=self._root, capture_output=True, text=True, encoding="utf-8",
        )
        # git grep answers 1 when nothing matches, and 2 or more when it could not search.
        if listed.returncode > 1:
            raise SpecFilesUnsearchable(self._root, listed.stderr.strip())
        return sorted(line for line in listed.stdout.splitlines() if line.strip())


def _replaced_in(text: str) -> list[tuple[int, str]]:
    """The line and kind of each hook in text that a later hook of its kind in the same group replaces."""
    # The `with` lines open above the line being read, each as its indent and line number, innermost last.
    open_groups: list[tuple[int, int]] = []
    first_hook: dict[tuple[int, str], int] = {}
    replaced: list[tuple[int, str]] = []
    for number, line in enumerate(_outside_strings(text), start=1):
        opened = _WITH.match(line)
        if opened is None:
            continue
        indent = len(opened.group("indent"))
        while open_groups and open_groups[-1][0] >= indent:
            open_groups.pop()
        hook = _HOOK.match(line)
        if hook is not None:
            group = open_groups[-1][1] if open_groups else 0
            key = (group, hook.group("kind"))
            if key in first_hook:
                replaced.append((first_hook[key], hook.group("kind")))
            first_hook[key] = number
        open_groups.append((indent, number))
    return sorted(replaced)


def _outside_strings(text: str) -> list[str]:
    """The lines of text with the lines inside a multi-line string made empty, so a spec written in a string is no hook."""
    lines = text.splitlines()
    try:
        for token in tokenize.generate_tokens(io.StringIO(text).readline):
            if token.type == tokenize.STRING and token.end[0] > token.start[0]:
                for row in range(token.start[0] + 1, token.end[0] + 1):
                    lines[row - 1] = ""
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return text.splitlines()
    return lines
