"""Copies of ``story_test.py`` a project may hold, for the specs of what an answer says of one that leaves out givens."""

from __future__ import annotations

from pathlib import Path

from cdd_guidance.practices.stories.model.story_test_copy import TEMPLATE
from cdd_guidance.practices.stories.model.story_test_trial import answer_said, tried

NEW = TEMPLATE.read_text(encoding="utf-8")
CHANGED_BY_THE_PROJECT = f"{NEW}\n# The project's own change.\n"
# A copy as the template was before it ran the givens of a Background beside its scenarios (card 934afc5ccc2b).
_BESIDE = "beside = [each for each in backgrounds if"
assert _BESIDE in NEW
OLDER = NEW.replace(_BESIDE, "beside = [each for each in () if")


class TrialInThisProcess:
    """A trial run without a process of its own, for a copy that only loads Mamba."""

    def output(self, copy: Path, shape: str, root: Path) -> str:
        return answer_said(tried(str(copy), shape))


class TrialPrinting(TrialInThisProcess):
    """A trial of a copy that prints before as it loads and after as it ends; one that answers nothing when answers is
    false, as of a copy that ends its process as it loads."""

    def __init__(self, before: str, after: str, answers: bool) -> None:
        self._before, self._after, self._answers = before, after, answers

    def output(self, copy: Path, shape: str, root: Path) -> str:
        return f"{self._before}{super().output(copy, shape, root) if self._answers else ''}{self._after}"
