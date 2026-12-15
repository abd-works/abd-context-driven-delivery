"""NodeChanges and FilesWritten. What an edit of a story map changed of the knowledge graph's nodes, by path, and the
files a save writes for it, kept so a refused save puts every one back."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.edit_in_log import with_endings_of
from harness.graph.file_lines import bytes_at, long_path, text_at
from harness.graph.file_texts import FileTexts
from harness.guidance.kept_document import KeptDocument
from harness.guidance.practice_formats import Rendered
from harness.markdown.format import Format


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

    def __init__(self, shown: dict[str, tuple], edited: StoryMap) -> None:
        held = {part.read_path: part for part in edited.written_parts if part.read_path}
        self.renamed: dict[str, str] = {path: held[path].name for path, was in shown.items() if path in held and held[path].name != was[0]}
        self.removed: frozenset[str] = frozenset(path for path in shown if path not in held)
        self.changed: frozenset[str] = self.removed | {path for path, was in shown.items() if path in held and said(held[path]) != was}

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
        """Take each story the edit removed off the increments of story_map that delivered or retired it."""
        for increment in story_map.increments:
            kept = [story for story in increment.stories if story.read_path not in self.removed]
            if len(kept) != len(increment.stories):
                increment.stories = kept
            if any(story.read_path in self.removed for story in increment.retires):
                increment.retires = [story for story in increment.retires if story.read_path not in self.removed]


def said(part) -> tuple:
    """What part says, which an edit can write anew: its name, its description and, for a step, its text."""
    return (part.name, getattr(part, "description_text", "") or "", getattr(part, "text", "") or "")


class FilesWritten:
    """*FilesWritten* is every file one save writes, each written through the Render action's write path
    (*KeptDocument*, which keeps what only the file held, except what it held of the nodes the edit changed), and what
    each held before, so a save refused after some files were written puts every one back as it was."""

    def __init__(self, texts: FileTexts) -> None:
        self._texts = texts
        # What each file written held before the save first wrote it; none for a file that was not there.
        self._before: dict[Path, str | None] = {}

    def save(self, path: Path, format: Format, rendered: Rendered, as_read: bool = False) -> Path:
        """Write rendered over the file at path in format, keeping what only the file held; answer the path. A file rendered as_read, from every line it was read
        with but those the edit changed, such as a thin slice, is written as
        rendered: a line it no longer holds is one the edit took out, and putting it back would undo the edit."""
        before = text_at(path) if long_path(path).is_file() else ""
        self._before.setdefault(path, before if long_path(path).is_file() else None)
        text = str(rendered.content) if as_read else KeptDocument(format, rendered.layout_kept).onto(before, str(rendered.content)).text
        if text != before or not long_path(path).is_file():
            self._written(path, text)
        return path

    def _written(self, path: Path, text: str) -> None:
        """Write text over the file at path as it is now, each line ended as the file's are."""
        there = long_path(path).is_file()
        held = bytes_at(path).decode("utf-8") if there else ""
        self._texts.write_now(path, with_endings_of(text, held) if there else text, held if there else None)

    @property
    def paths(self) -> list[Path]:
        """Every file the save wrote or made."""
        return list(self._before)

    def put_back(self) -> None:
        """Put every file written back as it was before the save; a file the save made is deleted."""
        for path, text in self._before.items():
            if text is None:
                self._texts.take_away(path)
            else:
                self._written(path, text)
