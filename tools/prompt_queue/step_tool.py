"""StepTool — the CDD tool a queue step's text names, as the robots' official CDD tool list writes it."""
from __future__ import annotations

import re
import threading

from harness.guidance.action_catalogue import ACTION_CATALOGUE
from harness.guidance.guidance import FidelityGuidance
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE, PracticeSet, PracticesNotRegistered

# `<action> <practice>-<fidelity> in <format>`, such as `generate stories-scenarios in markdown`, anywhere in a step.
_NAMED_TOOL = re.compile(r"\b([a-z_]+)\s+([a-z]+(?:-[a-z]+)+)\s+in\s+([a-z]+)\b")


class _HeldPractices:
    """Every registered practice, made once in the process the first time a step is read: what a fidelity's stage and
    its practice's name and colour are is the same for every queue, so each queue read only looks a fidelity up."""

    def __init__(self) -> None:
        self._practices: PracticeSet | None = None
        self._lock = threading.Lock()

    def practices(self) -> PracticeSet:
        with self._lock:
            if self._practices is None:
                self._practices = PRACTICE_CATALOGUE.create_all()
            return self._practices


_HELD_PRACTICES = _HeldPractices()

# A word of a practice's slug this short is its initials, such as `ddd` or `ux`, read in capitals.
_INITIALS_LONGEST = 3


def _name_in_words(practice_slug: str) -> str:
    """A practice's name in words from its slug, such as Clean Engineering for `clean-engineering` and DDD for `ddd`."""
    return " ".join(word.upper() if len(word) <= _INITIALS_LONGEST else word.capitalize() for word in practice_slug.split("-"))


class StepTool:
    """*StepTool* is the CDD tool a step's text names: its action, its fidelity's slug and its format, with the stage
    that fidelity is in and its practice's short name and colour, which the queue band draws as the chat bar's marks."""

    def __init__(self, action: str, fidelity: str, format: str, stage: str, practice: str, colour: str, practice_name: str) -> None:
        self.action = action
        self.fidelity = fidelity
        self.format = format
        self.stage = stage
        self.practice = practice
        self.colour = colour
        self.practice_name = practice_name

    @classmethod
    def named_in(cls, text: str) -> StepTool | None:
        """The tool text names; none when it names no action of the action catalogue before the slug of a fidelity a
        registered practice has."""
        for action, slug, format in _NAMED_TOOL.findall(text):
            found = cls._of(action, slug, format)
            if found is not None:
                return found
        return None

    @classmethod
    def _of(cls, action: str, slug: str, format: str) -> StepTool | None:
        if action not in ACTION_CATALOGUE.names:
            return None
        try:
            practices = _HELD_PRACTICES.practices()
        except PracticesNotRegistered:
            return None
        fidelity = practices.answering(slug)
        practice = practices.practice_answering(slug)
        if not isinstance(fidelity, FidelityGuidance) or practice is None:
            return None
        return cls(action, slug, format, fidelity.stage, practice.short_name, practice.colour, _name_in_words(practice.slug))

    @property
    def words(self) -> str:
        """The tool in words, as the band's tip over its marks reads it: its practice's name, its stage, its fidelity,
        its action and its format, such as Clean Engineering · specification · clean-engineering-model · generate · markdown."""
        return " · ".join((self.practice_name, self.stage, self.fidelity, self.action, self.format))

    @property
    def data(self) -> dict:
        """What the band reads of it, beside its step's text and state."""
        return {"action": self.action, "fidelity": self.fidelity, "format": self.format, "stage": self.stage,
                "practice": self.practice, "colour": self.colour, "words": self.words}
