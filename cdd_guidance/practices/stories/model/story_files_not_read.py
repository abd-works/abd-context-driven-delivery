"""StoryFilesNotRead. Where a story of the map is written while the graph, opened by names, has read none of its files:
the folder the story's path names says which files can hold it (*StoryFilesBehind*), and the story headings of a file that
several stories share say which of them it holds, so a drawing of the map links the story to its scenarios without
reading them into the graph."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple, Optional

from harness.annotations.name import Name
from harness.graph.file_lines import long_path, text_at
from harness.guidance.link_target import LinkTarget
from harness.markdown.markdown import MarkdownText
from harness.process.texts_waiting import mark_waiting

from cdd_guidance.practices.stories.model.markdown.scenario_file import stories_headed
from cdd_guidance.practices.stories.model.story_files_behind import StoryFilesBehind

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.graph_reading import StoriesReading

_MARKDOWN = ".md"


class _HeadedStory(NamedTuple):
    """One story a scenarios file writes: the last part of its path, and the line and anchor of its heading."""

    slug: str
    line: int
    anchor: str


class StoryFilesNotRead:
    """The file each story of the map stories reads is written in, found without reading it into the graph."""

    def __init__(self, stories: StoriesReading) -> None:
        self._stories = stories
        self._behind = StoryFilesBehind(stories)
        # The stories each scenarios file writes, kept with the size and time the file had when its text was looked at: a
        # drawing of the map asks for every story of it, and several stories share one file.
        self._headed: dict[Path, tuple[tuple[int, int], tuple[_HeadedStory, ...]]] = {}

    def link_of(self, story: Node) -> Optional[LinkTarget]:
        """The scenarios file that writes story, at its heading, with the heading's anchor when the file holds other
        stories too; else the story test in code in its own folder, or named for it; none for a story the map alone
        writes, or one whose files the graph has read, which its node then says."""
        manifest = self._stories.graph.manifest
        if not self._stories.graph.reads.opened_by_names or manifest is None:
            return None
        files = sorted(self._behind.of(story), key=lambda path: path.suffix.lower() != _MARKDOWN)
        if all(manifest.file_key.keeps(file) for file in files):
            return None
        return next((link for path in files for link in [self._link_in(path, story)] if link is not None), None)

    def _link_in(self, path: Path, story: Node) -> Optional[LinkTarget]:
        above, _, slug = story.path.rpartition("/")
        is_own = not path.parent.as_posix().endswith(f"/{above}")
        if path.suffix.lower() != _MARKDOWN:
            return LinkTarget(path) if is_own or Name(path.name.split("_story.")[0].split(".")[0]).kebab == slug else None
        headed = self._stories_in(path)
        found = next((each for each in headed if each.slug == slug), headed[0] if is_own and headed else None)
        if found is None:
            return None
        return LinkTarget(path, found.anchor if len(headed) > 1 else "", found.line)

    def _stories_in(self, path: Path) -> tuple[_HeadedStory, ...]:
        stat = long_path(path).stat()
        state = (stat.st_size, stat.st_mtime_ns, mark_waiting(path))
        kept = self._headed.get(path)
        if kept is None or kept[0] != state:
            text = text_at(path)
            anchors = {section.start_line: section.anchor for section in MarkdownText(text).sections()}
            headed = tuple(_HeadedStory(Name(name).kebab, line, anchors.get(line, "")) for line, name in stories_headed(text, path))
            kept = self._headed[path] = (state, headed)
        return kept[1]
