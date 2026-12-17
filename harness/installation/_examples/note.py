"""A note: the smallest marked toolset that draws every kind of generated view, for the language adapter's spec.

It lives under `_examples/`, which the install scan skips, so it never reaches a real install.
"""

from __future__ import annotations

from typing import Annotated, Self

from harness.agent_tools import agent_toolset
from harness.agent_tools.agent_tools import agent_tool, tool_subject
from harness.installation.data_class import SourceFile, data_field, edits, identity, language_adapter
from harness.mcp.mcp_annotations import mcp


@identity("name")
@language_adapter(language="typescript")
@agent_toolset
class Note:
    """Hold one note: a title, its text, and whether it is pinned."""

    def __init__(self, name: str = "note", title: str = "", text: str = "", is_pinned: bool = False, folder: str = "") -> None:
        self._name = name
        self._title = title
        self._text = text
        self._is_pinned = is_pinned
        self._folder = folder

    @classmethod
    @tool_subject
    def load(cls, note: str) -> Note:
        return cls(note)

    @classmethod
    @mcp
    @agent_tool
    def new(cls, title: str) -> Note:
        """Write a new note with this title."""
        return cls(title.lower(), title)

    @mcp
    @agent_tool
    def update_text(self, text: str) -> Note:
        """Replace the note's text; its argument shares the field's name, so the view edits text inline."""
        self._text = text
        return self

    @mcp
    @agent_tool
    @edits("title")
    def rename(self, new_title: str) -> Note:
        """Give the note a new title; @edits says it changes title, since its argument is named differently."""
        self._title = new_title
        return self

    @mcp
    @agent_tool
    def pin(self) -> Note:
        """Pin the note; it takes no arguments, so the view draws a button."""
        self._is_pinned = True
        return self

    @mcp
    @agent_tool
    def show(self) -> Self:
        """Answer the note as it is now; the view reads a note it was handed unread through it, and reads the note
        again after an operation that answers something else."""
        return self

    @mcp
    @agent_tool
    @edits("folder")
    def file_under(self, folder: str) -> str:
        """Move the note into folder and answer the folder, not the note; it says it changes folder, so the view edits
        folder inline and reads the note again once it is saved."""
        self._folder = folder
        return folder

    @mcp
    @agent_tool
    def word_count(self) -> int:
        """Count the note's words; it answers with something other than the note, so the view shows the answer."""
        return len(self._text.split())

    @property
    @data_field
    def name(self) -> str:
        return self._name

    @property
    @data_field
    def title(self) -> str:
        return self._title

    @property
    @data_field
    def text(self) -> str:
        return self._text

    @property
    @data_field
    def is_pinned(self) -> bool:
        return self._is_pinned

    @property
    @data_field
    def folder(self) -> str:
        return self._folder

    @property
    @data_field
    def source(self) -> Annotated[str, SourceFile]:
        """The file the note was written from; a view opens it at line."""
        return "notes/note.md"

    @property
    @data_field
    def line(self) -> int | None:
        return 1
