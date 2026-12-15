"""ScenariosFileJoined: a scenarios file that a move of a story's scenarios into another scenarios file of its folder
left heading no story, joined to that file (card df1025fcc70a). The file is taken away, and each story test of its
folder named for it is given the other file's name, so the story tests of a sub-epic stay named for the scenarios file
that holds its stories, as the hand merge of Choose And Hand Off Session into Work In A Session named them (3835c007b).
The folder still gives each story test its path (the graph-identity rule), so only the names change."""

from __future__ import annotations

import re
from pathlib import Path

from cdd_guidance.practices.stories.model.story_map_files import STORY_FILE_SUFFIXES

# A heading of a story, or of a scenario a story's own file writes under no story heading.
STORY_OR_SCENARIO = re.compile(r"^#{1,6}\s+(Story(?!\s+Background\b)|Scenario|Scenario Outline)\s*[:\-]", re.IGNORECASE | re.MULTILINE)
_FENCED = re.compile(r"^\s*(```|~~~).*?^\s*(```|~~~)", re.MULTILINE | re.DOTALL)


def heads_no_story(text: str) -> bool:
    """Whether text, a markdown scenarios file, heads no story and no scenario outside a fenced block: what is left of a
    file whose last story's scenarios moved out, such as its sub-epic's heading, domain terms and Examples, which go to
    the file they moved into (*TextLeftInScenariosFile*)."""
    return STORY_OR_SCENARIO.search(_FENCED.sub("", text)) is None


class ScenariosFileJoined:
    """left, a scenarios file heading no story now, joined to into, another scenarios file of its folder or the story's
    own folder under it. A story test of left's folder is named for left when its name starts with left's stem, snake
    case before ``_story.`` (``work_in_a_session_story.test.py``) or kebab case before ``.story.``
    (``work-in-a-session.story.domain.spec.py``); it is given into's stem in the same case."""

    def __init__(self, left: Path, into: Path) -> None:
        self._left = left
        self._into = into
        self._old, self._new = _stem(left), _stem(into)

    def renames(self) -> list[tuple[Path, Path]]:
        """Each story test named for left and the place into's name gives it; one whose new name is already taken is
        left where it is, since its folder still gives it its path and nothing would hold the file there."""
        pairs = [(file, file.with_name(self._renamed(file.name))) for file in self._named_for_left()]
        return [(old, new) for old, new in pairs if not new.exists()]

    def text_renamed(self, text: str, renames: list[tuple[Path, Path]]) -> str:
        """text, a story test renamed, naming into where it named left: left's file name, the name of each story test
        of renames, and left's kebab stem where it loads the shared file of its name
        (``load_shared(__file__, "work-in-a-session")``)."""
        text = text.replace(self._left.name, self._into.name)
        for old, new in renames:
            text = text.replace(old.name, new.name)
        return self._shared_loaded_anew(text, renames)

    def _shared_loaded_anew(self, text: str, renames: list[tuple[Path, Path]]) -> str:
        """text with each ``load_shared`` call of left's kebab stem naming into's, when the shared file it loads is one
        of renames; a shared file left where it is, its new name taken, is still loaded by its old one, and the same
        words quoted anywhere else, such as a step's, are the person's."""
        stem = _kebab(self._old)
        if not any(old.name.startswith(f"{stem}.story.shared.") for old, _new in renames):
            return text
        loaded = re.compile(rf"(\bload_shared\(\s*[^,()]+,\s*)([\"']){re.escape(stem)}\2")
        return loaded.sub(lambda call: f"{call.group(1)}{call.group(2)}{_kebab(self._new)}{call.group(2)}", text)

    def _named_for_left(self) -> list[Path]:
        if not self._left.parent.is_dir():
            return []
        return sorted(file for file in self._left.parent.iterdir() if file.is_file() and not file.name.endswith(STORY_FILE_SUFFIXES) and self._renamed(file.name) != file.name)

    def _renamed(self, name: str) -> str:
        """name with left's stem, in either case, given into's; name as it is when it starts with neither."""
        for old, new, after in ((self._old, self._new, "_story."), (_kebab(self._old), _kebab(self._new), ".story.")):
            if name.startswith(f"{old}{after}"):
                return f"{new}{name[len(old):]}"
        return name


def _stem(file: Path) -> str:
    """The snake case stem a scenarios file is named by, before its ``_story.test.md`` or ``_story.spec.md``."""
    return next((file.name[:-len(suffix)] for suffix in STORY_FILE_SUFFIXES if file.name.endswith(suffix)), file.stem)


def _kebab(stem: str) -> str:
    return stem.replace("_", "-")
