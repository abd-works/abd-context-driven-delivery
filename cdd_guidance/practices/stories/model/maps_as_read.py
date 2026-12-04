"""MapsAsRead. The map an edit to a Stories file writes back, as the Stories reading of the knowledge graph reads it."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.graph_reading import StoriesReading
    from cdd_guidance.practices.stories.model.story_map import StoryMap


class MapsAsRead:
    """The map each Stories file is read as by itself, in its format's classes, which an edit writes back: a markdown
    story map or scenarios file keeps every line the graph keeps no node for (the lines above a map's first epic, a
    scenarios document's own lines, an outline's, the thin slice beside a map), so a save changes only what the edit
    changes; a story map in another format is read by the format that reads its extension; a story test, which is read
    and not edited, is read onto its story map. The Story UI asks the reading for it, so no view reads a Stories file
    itself. Each ask reads the file as it is now, since the edit that asks writes its own changes into the map it is
    handed."""

    def __init__(self, reading: StoriesReading) -> None:
        self._reading = reading

    def of(self, path: Path, project: Path) -> StoryMap:
        """The map an edit to the Stories file at path writes back, each node naming its file from project."""
        practice = self._reading.practice
        story_files = practice.story_files(project)
        if story_files.reader_of(Path(path)) is not None:
            return story_files.story_map_of([path])
        return practice.formats.for_file(Path(path)).opened_from(Path(path), project)
