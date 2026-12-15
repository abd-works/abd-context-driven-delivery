"""StoryTestKept. The one check every edit of a story test passes before the file is written: it still reads as code, and
every scenario, every call and every line a person wrote is still there but those the edit takes out."""

from __future__ import annotations

from collections import Counter
from functools import cached_property
from typing import List, Optional

from cdd_guidance.practices.stories.model.story_calls import CodeNotRead, StoryCall, every_call, story_calls
from cdd_guidance.practices.stories.model.story_test_left import StoryTestLeft

_LEFT = "so the file is left as it was: make the edit there by hand, then call graph.synch"


class StoryTestKept:
    """*StoryTestKept* is a story test as an edit of it found it (before) and would leave it (after), with the lines the
    edit means to take out or to write anew (given_up) and the scenarios it takes out or renames (scenarios_given_up)."""

    def __init__(self, before: List[str], after: List[str], is_python: bool) -> None:
        self._before, self._after = before, after
        self._is_python = is_python

    @property
    def reads_after(self) -> bool:
        """Whether what the edit leaves reads as code of its language."""
        return self._calls_after is not None

    @property
    def still_reads(self) -> bool:
        """Whether the edit leaves code its language reads, where it found some."""
        return self.reads_after or self._calls_before is None

    def refuse_lost(self, given_up: List[str], scenarios_given_up: List[str]) -> None:
        """Refuse the edit (*StoryTestLeft*) when it would leave no code its language reads, or lose a scenario or a line
        it does not say it takes."""
        if not self.still_reads:
            raise StoryTestLeft(f"the edit would leave it no longer reading as code, {_LEFT}")
        if self._calls_before is not None:
            lost = _scenarios(self._calls_before) - _scenarios(self._calls_after) - Counter(scenarios_given_up)
            if lost:
                raise StoryTestLeft(f"the edit would lose its scenario '{next(iter(lost))}', {_LEFT}")
        lines = _said(self._before) - _said(self._after) - _said(given_up)
        if lines:
            line = next(at for at, line in enumerate(self._before) if line.strip() in lines)
            raise StoryTestLeft(f"would be lost, {_LEFT}", line + 1, self._before[line].strip())

    @cached_property
    def _calls_before(self) -> Optional[List[StoryCall]]:
        return self._calls(self._before)

    @cached_property
    def _calls_after(self) -> Optional[List[StoryCall]]:
        return self._calls(self._after)

    def _calls(self, lines: List[str]) -> Optional[List[StoryCall]]:
        """The story test's calls on lines; none when they do not read as code."""
        try:
            return story_calls("\n".join(lines), self._is_python)
        except CodeNotRead:
            return None


def _scenarios(calls: List[StoryCall]) -> Counter:
    return Counter(call.said or "" for call in every_call(calls) if call.verb == "scenario")


def _said(lines: List[str]) -> Counter:
    return Counter(line.strip() for line in lines if line.strip())
