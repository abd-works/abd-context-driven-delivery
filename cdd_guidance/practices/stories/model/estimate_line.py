"""The line an epic's estimate is written on, as the stories sketch template writes it: ``* approx 4-5 more stories``.

A story map written by hand holds ``* `` lists of its own, under an epic, under a story and in the sections after the
map, so the word approx is what tells an estimate from a person's bullet, where the line alone does not."""

from __future__ import annotations

import re

_ESTIMATE_LINE = re.compile(r"^\s*\*\s+(?P<estimate>approx(?:imately)?\b(?:.*\S)?)\s*$", re.IGNORECASE)
# An estimate that counts stories, as the template writes one, `approx 4-5 more stories (gift wrap)`, or a number alone.
_STORIES = re.compile(r"^approx(?:imately)?\W*(?:\d[\d\s\W]*)?(?:$|(?<=\s)(?:[a-z-]+\s+){0,2}(?:stories|story)\b)", re.IGNORECASE)
_APPROX = re.compile(r"^approx(?:imately)?\b", re.IGNORECASE)
# The words a person says in approx's place, before the number.
_ABOUT = re.compile(r"^(?:about|around|roughly|circa|ca\.?|~)\s*(?=\d)", re.IGNORECASE)
_STAR = re.compile(r"^\*\s+")


def estimate_on(line: str) -> str:
    """The estimate line writes; empty when it writes none."""
    found = _ESTIMATE_LINE.match(line)
    return found.group("estimate") if found else ""


def counts_stories(estimate: str) -> bool:
    """Whether estimate, as ``estimate_on`` gives it, counts stories, so its line is no bullet of a person's own."""
    return _STORIES.match(estimate) is not None


def as_estimate(text: str) -> str:
    """text, an estimate as a person or a drawing gives it, as its line says it: on one line, without the ``* `` before
    it, opening with approx; empty when it is."""
    said = _STAR.sub("", " ".join(text.split()))
    return said if not said or _APPROX.match(said) else f"approx {_ABOUT.sub('', said)}"


def estimate_line(estimate: str) -> str:
    """The line estimate is written on."""
    return f"* {as_estimate(estimate)}"
