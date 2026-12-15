"""StoryFolderMoved: the story files of one format moved from the folder under story_tests that an epic's old path names
to the folder its path names now, so the folder still gives each file its path (the graph-identity rule): a move of an
epic under another epic moves the story files under it, each format its own files. A markdown file moved has each
relative link it writes rewritten to reach what it reached from its old folder, and a TypeScript or JavaScript file each
module it imports by a relative path."""

from __future__ import annotations

import os
import posixpath
import re
import stat
from pathlib import Path

from harness.graph.file_lines import long_path
from harness.process.file_swap import take_away


# A markdown link's target written relative to the file: not an anchor in the file, an address, or a path from the root.
RELATIVE_LINK = re.compile(r"\]\((?P<target>(?![#/]|[A-Za-z][A-Za-z0-9+.-]*:)[^)\s#]+)(?P<anchor>#[^)\s]*)?\)")
_MARKDOWN_SUFFIXES = (".md", ".markdown")
# A module a TypeScript or JavaScript file imports by a path relative to its own folder: `from "../../story-test"`,
# `import "./setup"`, `require('../steps')`, `import("./lazy")`.
RELATIVE_IMPORT = re.compile(r"""(?P<lead>\bfrom\s+|\brequire\(\s*|\bimport\s*\(\s*|\bimport\s+)(?P<quote>["'])(?P<target>\.{1,2}/[^"'\n]*)(?P=quote)""")
SCRIPT_SUFFIXES = (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs")


def relative_links_moved(text: str, old_folder: str, new_folder: str, old_base: str, new_base: str) -> tuple[str, dict[str, str]]:
    """text, markdown written in old_folder, as written in new_folder, both from story_tests: each relative link reaches
    from new_folder what it reached from old_folder, a target under old_base, a folder a move takes to new_base, reached
    at its new place; with each target rewritten, old to new."""
    rewritten: dict[str, str] = {}

    def reached_from_there(link: re.Match) -> str:
        target = link.group("target")
        reached = posixpath.normpath(posixpath.join(old_folder, target))
        if reached == old_base or reached.startswith(f"{old_base}/"):
            reached = new_base + reached[len(old_base):]
        moved = posixpath.relpath(reached, new_folder)
        if moved != target:
            rewritten[target] = moved
        return f"]({moved}{link.group('anchor') or ''})"

    return RELATIVE_LINK.sub(reached_from_there, text), rewritten


def relative_imports_moved(text: str, old_folder: str, new_folder: str, old_base: str, new_base: str) -> str:
    """text, TypeScript or JavaScript in old_folder, as written in new_folder, both from story_tests: each module it
    imports by a relative path imported from new_folder as it was from old_folder, a module under old_base, a folder a
    move takes to new_base, imported at its new place."""

    def imported_from_there(found: re.Match) -> str:
        reached = posixpath.normpath(posixpath.join(old_folder, found.group("target")))
        if reached == old_base or reached.startswith(f"{old_base}/"):
            reached = new_base + reached[len(old_base):]
        moved = posixpath.relpath(reached, new_folder)
        moved = moved if moved.startswith(".") else f"./{moved}"
        return f"{found.group('lead')}{found.group('quote')}{moved}{found.group('quote')}"

    return RELATIVE_IMPORT.sub(imported_from_there, text)


def links_to_moved_files(text: str, folder: Path, old_folder: Path, new_folder: Path) -> tuple[str, dict[str, str]]:
    """text, markdown written in folder, such as the story map beside story_tests, with each relative link to a file
    under old_folder that is now at the same place under new_folder, as a move of story files from one to the other
    put it, leading there, its anchor kept; with each target rewritten, old to new. A link to any other file stays as it
    is, and so does one whose file is not at the new place, so a move made earlier, which left the links behind, has
    them led there by the next (card eadf8b9128b7)."""
    rewritten: dict[str, str] = {}

    def led_there(link: re.Match) -> str:
        target = link.group("target")
        reached = Path(os.path.normpath(folder / target))
        if not reached.is_relative_to(old_folder):
            return link.group(0)
        there = new_folder / reached.relative_to(old_folder)
        if not long_path(there).is_file():
            return link.group(0)
        rewritten[target] = Path(os.path.relpath(there, folder)).as_posix()
        return f"]({rewritten[target]}{link.group('anchor') or ''})"

    return RELATIVE_LINK.sub(led_there, text), rewritten


class StoryFileInTheWay(FileExistsError):
    """A story file is already at the place a move would put another, with other text: moving over it would lose it."""

    def __init__(self, moved: Path, there: Path) -> None:
        super().__init__(f"{there} already holds other text than {moved}, which the move would put there")
        self.moved = moved
        self.there = there


class StoryFolderMoved:
    """The files ending with suffix under the folder of story_tests an epic's or story's old path names, each moved to
    the same place under the folder its path names now, and every folder the move emptied taken away, up to
    story_tests."""

    def __init__(self, story_tests: Path, old_path: str, new_path: str, suffix: str) -> None:
        self._story_tests = story_tests
        self._old = story_tests / old_path
        self._new = story_tests / new_path
        self._suffix = suffix
        # Each relative link target a moved markdown file writes that its move rewrote, old to new, by its new place.
        self.links_rewritten: dict[Path, dict[str, str]] = {}

    def moved(self) -> list[tuple[Path, Path]]:
        """Move each file, and answer each file's old and new place, so the graph takes the move: none when old holds
        no such file, as once the move was already made. A file already at its new place with the same text is left
        there and its copy at the old place taken away; one with other text is refused (*StoryFileInTheWay*) before any
        file moves."""
        if self._old == self._new or not long_path(self._old).is_dir():
            return []
        pairs = [(file, self._new / file.relative_to(self._old)) for file in self._files()]
        texts = {file: self._text_moved(file, there) for file, there in pairs}
        for file, there in pairs:
            if long_path(there).is_file() and long_path(there).read_bytes() != texts[file]:
                raise StoryFileInTheWay(file, there)
        for file, there in pairs:
            self._move(file, there, texts[file])
        self._emptied_folders_taken_away()
        return pairs

    def _files(self) -> list[Path]:
        return sorted(file for file in Path(long_path(self._old)).rglob(f"*{self._suffix}") if file.is_file())

    def _text_moved(self, file: Path, there: Path) -> bytes:
        """What file holds once at there: as it is, but for a markdown file, whose relative links each reach from there
        what they reached from file's folder, a target the move takes too reached at its new place."""
        held = long_path(file).read_bytes()
        old_base, new_base = (folder.relative_to(self._story_tests).as_posix() for folder in (self._old, self._new))
        old_folder, new_folder = (folder.relative_to(self._story_tests).as_posix() for folder in (file.parent, there.parent))
        if file.name.lower().endswith(SCRIPT_SUFFIXES):
            return relative_imports_moved(held.decode("utf-8"), old_folder, new_folder, old_base, new_base).encode("utf-8")
        if not file.name.lower().endswith(_MARKDOWN_SUFFIXES):
            return held
        changed, rewritten = relative_links_moved(held.decode("utf-8"), old_folder, new_folder, old_base, new_base)
        if rewritten:
            self.links_rewritten[there] = rewritten
        return changed.encode("utf-8")

    def _move(self, file: Path, there: Path, text: bytes) -> None:
        long_path(there.parent).mkdir(parents=True, exist_ok=True)
        if long_path(there).is_file():
            take_away(long_path(file))
        elif text == long_path(file).read_bytes():
            os.replace(long_path(file), long_path(there))
        else:
            long_path(there).write_bytes(text)
            take_away(long_path(file))

    def _emptied_folders_taken_away(self) -> None:
        """Take away each folder under the old one that holds nothing now, the deepest first, then the old folder and
        each folder above it up to story_tests while it holds nothing."""
        under = sorted((each for each in Path(long_path(self._old)).rglob("*") if each.is_dir()), key=lambda each: len(each.parts), reverse=True)
        for folder in under:
            self._taken_away_when_empty(folder)
        folder = self._old
        while folder != self._story_tests and self._story_tests in folder.parents and self._taken_away_when_empty(Path(long_path(folder))):
            folder = folder.parent

    def _taken_away_when_empty(self, folder: Path) -> bool:
        """Take folder away when it holds nothing; whether it did. Windows marks a folder of the checkout read-only,
        which refuses its removal, so the mark is cleared first."""
        if not folder.is_dir() or any(folder.iterdir()):
            return False
        os.chmod(folder, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
        folder.rmdir()
        return True
