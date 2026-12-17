"""PythonStoryMap - runnable `*_story.test.py` per Story.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Callable, Dict, List, Optional

from cdd_guidance.practices.source_code import PYTHON
from cdd_guidance.practices.stories.model.code_story_map import CodeStoryMap
from cdd_guidance.practices.stories.model.python.nodes import FunctionDecorator, PythonEpic
from cdd_guidance.practices.stories.model.python.replay_lists import ReplayLists
from cdd_guidance.practices.stories.model.python.shared_story_file import SHARED_SUFFIX, SharedStoryFile, is_shared_story_file
from cdd_guidance.practices.stories.model.python.shared_story_moved import SharedStoryMoved
from cdd_guidance.practices.stories.model.python.story_file import PythonStoryFile
from cdd_guidance.practices.stories.model.story_file import StoryFile
from cdd_guidance.practices.stories.model.story_map import Background, Story
from cdd_guidance.practices.stories.model.story_writing import StepClause, StoryFilePlace, StoryWriting, background_examples_line, example_names_of, story_description, story_notes_lines


class PythonStoryWriting(StoryWriting):
    """How Python writes stories: `with story(...)`, `with scenario(...)`, and `with given(...)` blocks, the
    scenarios back to back, and the story's description and background as comments."""

    file_name_template = "{snake}_story.test.py"
    scenario_indent = "    "
    scenario_gap: List[str] = []
    quote_mark = '"'
    no_scenarios = ["    pass"]
    empty_block = ["pass"]
    # A step nobody has written yet: the line that fails until it is written, so a scenario's story test fails rather
    # than passing with nothing tested, and every read still takes the step as having no body (card 890959b3ddf7).
    placeholder = PYTHON.unfinished
    scenario_opening = "{indent}with scenario({name}):"
    step_opening = "{indent}with {verb}({text}):"
    and_opening = "{indent}with {verb}({text}):"
    and_verbs = ("and_", "but_")
    verbs = {"Given": "given", "When": "when", "Then": "then", "But": "but_", "And": "and_"}
    default_verb = "then"

    def file_header(self, place: StoryFilePlace) -> List[str]:
        names = example_names_of(place.stories)
        example_import = [f"from examples import {', '.join(names)}", ""] if names else []
        heading = [self.language.comment(f"Epic: {place.epic.name}"), self.language.comment(f"Orders: {place.orders}"), ""]
        return ["from __future__ import annotations", "", "from story_test import and_, background, but_, given, scenario, story, then, when", *example_import, "", *heading]

    def story_open(self, story: "Story") -> List[str]:
        lines = [self.language.comment(f"Story: {story.name}"), *story_description(story, "# "), *story_notes_lines(story, "# ")]
        if story.domain_terms:
            lines.append(self.language.comment("Domain terms: " + ", ".join(story.domain_terms)))
        return lines + background_examples_line(story, "# ") + [f"with story({self.quoted(story.name)}):"]

    def story_background_lines(self, background: "Background") -> List[str]:
        return self._background_lines(background, self.language.indent)

    def scenario_background_lines(self, background: "Background", indent: str) -> List[str]:
        return self._background_lines(background, indent)

    def _background_lines(self, background: "Background", indent: str) -> List[str]:
        """background as steps the story test runs before the scenarios beside it, or before the givens after it in the
        one scenario it is written in."""
        scope = background.name if re.fullmatch(r"\w+", background.name or "") else "each"
        lines = [f"{indent}with background.{scope}:"]
        for step in background.steps:
            lines.extend(self._step_lines(StepClause(step, "given"), indent + self.language.indent))
        return lines if background.steps else [*lines, *(f"{indent}{self.language.indent}{line}" for line in self.empty_block)]


class PythonStoryMap(CodeStoryMap):
    LEAF_EXTENSION = "_story.test.py"
    story_file_suffixes = (LEAF_EXTENSION, SHARED_SUFFIX)
    epic_class = PythonEpic
    language = PYTHON
    writing_class = PythonStoryWriting

    @classmethod
    def replay_lists_beside(cls, file: Path, text_of: Callable[[Path], str]) -> Dict[Path, ReplayLists]:
        """The lists of each Python file beside file, a shared story file, that replays it on a tier (*ReplayLists*)."""
        if not file.name.endswith(SHARED_SUFFIX):
            return {}
        slug = file.name.removesuffix(SHARED_SUFFIX)
        texts = {beside: text_of(beside) for beside in sorted(file.parent.glob(f"*{Path(SHARED_SUFFIX).suffix}")) if beside != file}
        return {beside: ReplayLists(text, slug) for beside, text in texts.items() if slug in text}

    @classmethod
    def story_parted(cls, shared: Path, own: Path, story: str, text_of: Callable[[Path], str]) -> Dict[Path, str]:
        """shared, a shared story file, without story's scenarios, own holding them alone (*SharedStoryMoved*), and each
        file that replays shared on a tier beside one that replays own, its lists each naming the scenarios its own
        shared file holds (*ReplayLists*)."""
        moved = SharedStoryMoved(text_of(shared), story)
        slug, own_slug = (file.name.removesuffix(SHARED_SUFFIX) for file in (shared, own))
        parted = {shared: moved.left, own: moved.taken}
        taken, left = (FunctionDecorator.scenario_paths_in(text) for text in (moved.taken, moved.left))
        for file, lists in cls.replay_lists_beside(shared, text_of).items():
            if not lists.replays:
                continue
            parted[file] = lists.naming_only(left) if moved.left else ""
            own_name = f"{own_slug}{file.name.removeprefix(slug)}" if file.name.startswith(slug) else f"{own_slug}.{file.name}"
            parted[own.parent / own_name] = ReplayLists(lists.naming_only(taken), slug).replaying(own_slug)
        return parted

    def story_file(self, path: str, content: str, project: Optional[Path] = None) -> StoryFile:
        """The story file at path: a shared story file, read from its scenario and step functions, or a story test,
        read block by block."""
        kind = SharedStoryFile if is_shared_story_file(content) else PythonStoryFile
        return kind(self, path, content, project if project is not None else self.project)
