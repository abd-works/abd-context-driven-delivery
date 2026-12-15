"""SaidOtherwise. A scenario and its story test that write as many steps have each step at the same place in both. Where one
writes more, the graph gives a step the first line of its kind in the test, which may be another step's, or a person's own.
No edit of the step writes on a line that says other words, or takes it out, and one that shares too few words with the step
(``is_another_step``) gives it no link either."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from harness.annotations.name import Name

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.location import Location

# A link a step's name was cut within, which keeps a step's first words alone.
_LINK_CUT = re.compile(r"\[([^\[\]]*)(?:\][^\]]*)?$")
# The fact a step keeps: what the line it was given says, by the name of the story test, where that is not what it says.
SAID_OTHERWISE_FACT = "said_otherwise_in"
# The fact a scenario keeps of each story test that writes other steps than it does, so that steps of it show no code
# there: the story test and what each of those steps says.
OTHER_STEPS_FACT = "other_steps_in"
# The share of the shorter text's words a line of a story test says at least to be shown as a step's code. It may only leave
# out a pair the steps' places made, never make one: a step is joined by its place alone. Of this repository's 114 pairs
# that say other words (2026-12-15), read one by one, 66 were the same step said a little otherwise and 48 another step: at
# this share 56 are left out, 45 of them another step's, where leaving out every pair that differs at all took all 66 too.
_SAME_STEP_SHARE = 0.6
# Words too common to tell one step from another.
_COMMON_WORDS = frozenset("a an and as for in is it its of on s that the to with".split())
_WORD = re.compile(r"[a-z0-9]+")


def is_said(name: str, words: str) -> bool:
    """Whether words, a step as a story test says it, are those of the step named name, its first words: without links,
    marks and case, each placeholder of a row in name standing for whatever words say there."""
    # The story map's module imports this one.
    from cdd_guidance.practices.stories.model.markdown.markup import words_in_code
    from cdd_guidance.practices.stories.model.story_map import PLACEHOLDER_WITHIN, STEP_NAME_LENGTH

    plain = words_in_code(name)
    cut = len(name.strip()) >= STEP_NAME_LENGTH
    if cut:
        plain = _LINK_CUT.sub(r"\1", plain)
    said = ".*".join(re.escape(Name(piece).kebab) for piece in PLACEHOLDER_WITHIN.split(plain))
    return re.match(said if cut else f"{said}$", Name(words).kebab) is not None


def is_another_step(said: str, written: str) -> bool:
    """Whether written, a line of a story test, shares too few words with said, the step it was given by its place among
    those of its kind, to be shown as that step's code (``_SAME_STEP_SHARE``)."""
    ours, theirs = (set(_WORD.findall(words.lower())) - _COMMON_WORDS for words in (said, written))
    return len(ours & theirs) < _SAME_STEP_SHARE * max(1, min(len(ours), len(theirs)))


class StepInCode(NamedTuple):
    """A step as a story test writes it: the line it begins on, its phase, given, when or then, and its words."""

    line: int
    phase: str
    words: str


class SaidOtherwise:
    """*SaidOtherwise* holds, for node, a step the graph read, what each line it was given by its kind alone says when those
    are other words than the step's, by the name of its story test."""

    def __init__(self, node: Node) -> None:
        self._node = node

    def keep(self, file: str, words: str) -> None:
        self._node.set_fact(SAID_OTHERWISE_FACT, {**self._held, Path(file).name: words})

    def keep_moved(self, was: str, now: str) -> None:
        """Have what the lines of was, a story test, say held as those of now, the story test they were moved to, and so
        for a scenario the steps it has no line for there."""
        others = self._node.data.get(OTHER_STEPS_FACT) or {}
        if was in others:
            self._node.set_fact(OTHER_STEPS_FACT, {now if file == was else file: steps for file, steps in others.items()})
        if Path(was).name in self._held:
            self._node.set_fact(SAID_OTHERWISE_FACT, {Path(now).name if file == Path(was).name else file: said for file, said in self._held.items()})

    def holds(self, place: Location) -> bool:
        """Whether the line at place says other words than the step, so an edit of the step leaves it alone."""
        return Path(place.file).name in self._held

    def said_in(self, file: str) -> str:
        """What its line in file, a story test, says where that is not what it says; empty where it says the same."""
        return self._held.get(Path(file).name, "")

    def drop_said_before(self, words: str) -> None:
        """Let go of each line that says words, what the step said before a change written only now, as after a restart
        its scenarios file holds the change and its story test does not: the line is the step's own."""
        if words and any(is_said(words, said) for said in self._held.values()):
            self._node.set_fact(SAID_OTHERWISE_FACT, {file: said for file, said in self._held.items() if not is_said(words, said)})

    @property
    def _held(self) -> dict[str, str]:
        # Its own alone: a fact asked of a step chained onto another is answered with that one's.
        return self._node.data.get(SAID_OTHERWISE_FACT) or {}
