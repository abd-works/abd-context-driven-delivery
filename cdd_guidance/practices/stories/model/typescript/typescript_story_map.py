"""TypeScriptStoryMap - runnable `{story_snake}_story.test.ts` under epic / sub-epic / story."""

from __future__ import annotations

from pathlib import Path

from cdd_guidance.practices.source_code import TYPESCRIPT
from cdd_guidance.practices.stories.model.brace_story import BraceStoryWriting
from cdd_guidance.practices.stories.model.script_story_map import ScriptStoryMap, script_story_file_suffixes
from cdd_guidance.practices.stories.model.typescript.nodes import TypeScriptEpic


class TypeScriptStoryWriting(BraceStoryWriting):
    """How TypeScript writes stories: a story file imports the story-test helpers from the step library folder,
    named from the workspace root (helpers), as a path alias resolves it, or as the project's own story tests do."""

    file_name_template = "{snake}_story.test.ts"

    def story_test_import(self, parent: str) -> str:
        return f'import {{ background, scenario, story }} from "{self.library_import or self.helpers}";'


class TypeScriptStoryMap(ScriptStoryMap):
    LEAF_EXTENSION = ".ts"
    story_file_suffixes = script_story_file_suffixes(LEAF_EXTENSION, ".tsx")
    seed_file = Path(__file__).resolve().parents[2] / "templates" / "ts" / "story-test.ts"
    epic_class = TypeScriptEpic
    language = TYPESCRIPT
    writing_class = TypeScriptStoryWriting
