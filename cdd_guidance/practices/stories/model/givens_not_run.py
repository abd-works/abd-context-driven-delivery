"""GivensNotRun. The Backgrounds of story tests whose givens nothing runs, which an edit of a Background tells in its
answer: such a given can fail and every scenario still passes, so nobody hears of it from the tests."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Iterator

from harness.graph.file_texts import FileChangedOutside

from cdd_guidance.practices.stories.model.comment_background import CommentBackground
from cdd_guidance.practices.stories.model.story_calls import CodeNotRead, StoryCall, every_call, story_calls
from cdd_guidance.practices.stories.model.story_map_files import is_screen_spec_file
from cdd_guidance.practices.stories.model.story_test_copy import TEMPLATE, CopyNotTried, CopyStopped, StoryTestCopy
from cdd_guidance.practices.stories.model.story_test_trial import TRIED

if TYPE_CHECKING:
    from harness.graph.file_texts import FileTexts

_PYTHON = ".py"
# The call a browser story test sets each of its tests up in.
_SET_UP = re.compile(r"\btest\.before(?:Each|All)\(")
_COPY_AGAIN = f"Copy {TEMPLATE} over it, then put back what the project changed in it"
_SAID_WITH = {"given": "given", "and": "and_", "but": "but_"}


class GivensNotRun:
    """*GivensNotRun* is the Backgrounds of files, story tests under root an edit of a Background is written in, that
    their project does not run, read in texts once the edit is written."""

    def __init__(self, texts: FileTexts, root: Path, files: list[str]) -> None:
        self._texts, self._root, self._files = texts, root, list(dict.fromkeys(files))

    @property
    def said(self) -> str:
        """Each story test with its Backgrounds that do not run, why, and what makes them run; empty when each runs."""
        return "\n".join(said for file in self._files for said in self._said_of(file))

    def _said_of(self, file: str) -> Iterator[str]:
        try:
            text = "\n".join(line.rstrip("\r\n") for line in self._texts.of(self._root / file))
            if is_screen_spec_file(file):
                yield f"{file}: CDD writes no Background in a browser story test: make {_set_up_said(text)} do what the Background says now"
                return
            calls = story_calls(text, file.endswith(_PYTHON))
        except (CodeNotRead, FileChangedOutside, OSError):
            return
        commented = [text.count("\n", 0, each.start) + 1 for each in CommentBackground.said_in(text, "#" if file.endswith(_PYTHON) else "//") if each.givens]
        if commented:
            yield (
                f"{file}: an older CDD wrote {_backgrounds_on(commented)} in comments, so no given there ever runs: "
                "take each out with background.remove, then add its givens again with scenario.new_background, which writes them as steps that run"
            )
        backgrounds = [call for call in every_call(calls) if call.verb == "background" and any(step.is_given for step in call.inside)]
        if file.endswith(_PYTHON) and backgrounds:
            yield from self._said_of_python(file, text, _StoryTestShape(calls), [text.count("\n", 0, call.start) + 1 for call in backgrounds])

    def _said_of_python(self, file: str, text: str, shape: "_StoryTestShape", lines: list[int]) -> Iterator[str]:
        """What the copy of ``story_test.py`` the Python story test imports makes of its Backgrounds, on lines."""
        copy = StoryTestCopy.run_by(self._root / file, text, self._root)
        if copy is None:
            yield f"{file}: {_backgrounds_on(lines)} cannot run, since the project holds no story_test.py, which the story test imports: copy {TEMPLATE} to {Path(file).parts[0]}/story_test.py"
            return
        held = copy.path.relative_to(self._root).as_posix()
        try:
            left_out = {shape.background_of(number) for number in copy.left_out(shape.text, self._root)}
        except CopyStopped as error:
            yield f"{file}: none of it runs with {_backgrounds_on(lines)}: {held}, the project's own copy of story_test.py, stops on it ({error}). {_COPY_AGAIN}"
            return
        except CopyNotTried as error:
            yield f"{file}: whether the givens of {_backgrounds_on(lines)} run is not known, since {held} could not be tried ({error}): make one of its givens fail and run the story test. {_COPY_AGAIN} where it still passes"
            return
        if left_out:
            yield (
                f"{file}: the givens of {_backgrounds_on([line for at, line in enumerate(lines) if at in left_out])} never run, and one that fails goes unseen: {held}, the project's own copy of story_test.py, "
                f"passes over them. {_COPY_AGAIN}"
            )


def _set_up_said(text: str) -> str:
    """Where text, a browser story test, sets its tests up."""
    lines = [str(text.count("\n", 0, call.start()) + 1) for call in _SET_UP.finditer(text)]
    return f"its set-up on line {' and '.join(lines)}" if lines else "each of its tests"


class _StoryTestShape:
    """The Backgrounds and scenarios of a Python story test, its calls, with nothing else of it: each kind of given a
    Background holds written once, numbered, and a scenario put beside the Backgrounds of a story that has none yet,
    since nothing runs without one. Two story tests of one shape are tried once."""

    def __init__(self, calls: list[StoryCall]) -> None:
        self._given_in: list[int] = []
        self._backgrounds = 0
        self.text = "\n".join(self._beside_scenarios(calls, 0)) + "\n"

    def background_of(self, number: int) -> int:
        """The place among the story test's Backgrounds that hold givens, from 0, of the one given number stands in."""
        return self._given_in[number]

    def _beside_scenarios(self, calls: list[StoryCall], depth: int) -> list[str]:
        """The lines of calls, those of a story or of a story test that writes no block of one."""
        lines = self._among(calls, depth)
        if any(call.verb == "background" for call in calls) and not any(each.verb == "scenario" for each in every_call(calls)):
            lines += [f'{"    " * depth}with scenario("shape"):', f"{'    ' * depth}    pass"]
        return lines

    def _among(self, calls: list[StoryCall], depth: int) -> list[str]:
        indent, lines = "    " * depth, []
        for call in calls:
            if call.verb == "story":
                lines += [f'{indent}with story("shape"):', *(self._beside_scenarios(call.inside, depth + 1) or [f"{indent}    pass"])]
            elif call.verb == "scenario":
                lines += [f'{indent}with scenario("shape"):', *(self._among(call.inside, depth + 1) or [f"{indent}    pass"])]
            elif call.verb == "background":
                lines += [f"{indent}with background.{call.scope or 'background'}:", *(self._givens_of(call, depth + 1) + self._among(call.inside, depth + 1) or [f"{indent}    pass"])]
        return lines

    def _givens_of(self, background: StoryCall, depth: int) -> list[str]:
        verbs, lines = list(dict.fromkeys(_SAID_WITH[call.verb] for call in background.inside if call.is_given)), []
        for verb in verbs:
            lines += [f'{"    " * depth}with {verb}("shape"):', f"{'    ' * depth}    {TRIED}({len(self._given_in)})"]
            self._given_in.append(self._backgrounds)
        self._backgrounds += bool(verbs)
        return lines


def _backgrounds_on(lines: list[int]) -> str:
    """The Backgrounds that stand on lines, as a sentence names them."""
    return f"the Background on line {lines[0]}" if len(lines) == 1 else f"the Backgrounds on lines {', '.join(map(str, lines[:-1]))} and {lines[-1]}"
