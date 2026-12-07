"""NodeChanges and FilesWritten. What an edit of a story map changed of the knowledge graph's nodes, by path, and the
files a save writes for it, kept so a refused save puts every one back."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from harness.guidance.kept_document import KeptDocument
from harness.guidance.practice_formats import Rendered
from harness.markdown.format import Format

from cdd_guidance.practices.stories.model.story_map_files import STORY_FILE_SUFFIXES

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_map import StoryMap


class NodeChanges:
    """*NodeChanges* is what an edit of a story map changed of the knowledge graph's nodes, by the path the graph held each at:
    each part it renamed, with its new name (``renamed``), each part it took off the map (``removed``), and every part
    whose name, description or step text it wrote anew or that it removed (``changed``), found by comparing what the
    parts of the map said when it was shown (``said``) with what the parts of the edited map say. A file that writes
    one of the renamed or removed nodes, such as a story's scenarios file beside the story map, takes the same changes
    (``made_on``), so every file holding the node says what the edit said; what a file wrote of a changed node is
    written anew, never kept as a line the render did not write (*KeptDocument*)."""

    def __init__(self, shown: dict[str, tuple], edited: StoryMap, marks: dict[str, str]) -> None:
        held = {part.read_path: part for part in edited.written_parts if part.read_path}
        self.renamed: dict[str, str] = {path: held[path].name for path, was in shown.items() if path in held and held[path].name != was[0]}
        self.removed: frozenset[str] = frozenset(path for path in shown if path not in held)
        self.changed: frozenset[str] = self.removed | {path for path, was in shown.items() if path in held and said(held[path]) != was}
        # The identity marks the files still write the changed nodes with, by which a render drops what a file wrote of
        # them (*KeptDocument*), until the marks are taken out of the files.
        self.marked: frozenset[str] = frozenset(marks[path] for path in self.changed if marks.get(path))

    def __bool__(self) -> bool:
        return bool(self.renamed or self.removed)

    @property
    def paths(self) -> set[str]:
        """The path of every node the edit renamed or removed."""
        return {*self.renamed, *self.removed}

    def made_on(self, story_map: StoryMap) -> None:
        """Make the changes on story_map, another file's map of the same nodes: each part it holds that the edit renamed
        takes its new name, and each it holds that the edit removed leaves it, with its increments."""
        for part in list(story_map.written_parts):
            if part.read_path in self.renamed:
                part.name = self.renamed[part.read_path]
            elif part.read_path in self.removed and getattr(part, "parent", None) is not None:
                part.leave()
        self.made_on_increments(story_map)

    def made_on_increments(self, story_map: StoryMap) -> None:
        """Take each story the edit removed off the increments of story_map that delivered it."""
        for increment in story_map.increments:
            kept = [story for story in increment.stories if story.read_path not in self.removed]
            if len(kept) != len(increment.stories):
                increment.stories = kept


def said(part) -> tuple:
    """What part says, which an edit can write anew: its name, its description and, for a step, its text."""
    return (part.name, getattr(part, "description_text", "") or "", getattr(part, "text", "") or "")


class FilesWritten:
    """*FilesWritten* is every file one save writes, each written through the Render action's write path
    (*KeptDocument*, which keeps what only the file held, except what it held of the nodes the edit changed), and what
    each held before, so a save refused after some files were written puts every one back as it was."""

    def __init__(self) -> None:
        # What each file written held before the save first wrote it; none for a file that was not there.
        self._before: dict[Path, str | None] = {}
        # Each file or folder the save moved, from where it was to where it went, in the order moved.
        self._moves: list[tuple[Path, Path]] = []

    def moved(self, folder: Path, to: Path, own_name: str, new_name: str) -> None:
        """Move folder, a node's folder of story files, to to, the folder its new path names, and each story file in it
        named for the node, own_name in snake case, to the name new_name gives it, so every file in it keeps its place
        under the node: a rename is a move."""
        to.parent.mkdir(parents=True, exist_ok=True)
        folder.rename(to)
        self._moves.append((folder, to))
        for file in sorted(to.iterdir()):
            renamed = _story_file_renamed(file.name, own_name, new_name)
            if file.is_file() and renamed is not None:
                file.rename(to / renamed)
                self._moves.append((file, to / renamed))

    def moved_to(self, path: Path) -> Path:
        """Where path is once the save's moves are made: under the folder it was moved to, by the name it was given."""
        for was, now in self._moves:
            if path == was or was in path.parents:
                path = now / path.relative_to(was)
        return path

    @property
    def moved_files(self) -> list[Path]:
        """Where every file the save moved was and where it is now, each a file the knowledge graph reads again."""
        folders = [now for was, now in self._moves if now.is_dir()]
        now = sorted({file for folder in folders for file in folder.rglob("*") if file.is_file()})
        return [*{self._was(file) for file in now}, *now]

    def _was(self, path: Path) -> Path:
        """Where path was before the save's moves."""
        for was, now in reversed(self._moves):
            if path == now or now in path.parents:
                path = was / path.relative_to(now)
        return path

    def save(self, path: Path, format: Format, rendered: Rendered, changed: frozenset[str] = frozenset(), as_read: bool = False) -> Path:
        """Write rendered over the file at path in format, keeping what only the file held but what it held of the
        nodes whose identities changed names; answer the path. A file rendered as_read, from every line it was read
        with but those the edit changed, such as a thin slice whose story bullets carry no identity, is written as
        rendered: a line it no longer holds is one the edit took out, and putting it back would undo the edit."""
        before = path.read_text(encoding="utf-8") if path.is_file() else ""
        self._before.setdefault(path, before if path.is_file() else None)
        text = str(rendered.content) if as_read else KeptDocument(format, rendered.layout_kept, changed=changed).onto(before, str(rendered.content)).text
        if text != before or not path.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return path

    @property
    def paths(self) -> list[Path]:
        """Every file the save wrote or made."""
        return list(self._before)

    def put_back(self) -> None:
        """Put every file written back as it was before the save; a file the save made is deleted."""
        for path, text in self._before.items():
            if text is None:
                path.unlink(missing_ok=True)
            else:
                path.write_text(text, encoding="utf-8")
        for was, now in reversed(self._moves):
            now.rename(was)


def _story_file_renamed(file_name: str, own_name: str, new_name: str) -> str | None:
    """The name a story file called file_name takes when the node it is named for, own_name in snake case, is renamed
    to new_name; none for a file named for another node."""
    suffix = next((each for each in STORY_FILE_SUFFIXES if file_name == f"{own_name}{each}"), None)
    return f"{new_name}{suffix}" if suffix is not None else None
