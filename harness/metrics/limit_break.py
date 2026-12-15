"""Break: a limit passed while the product runs; and KeptBreaks, which says which of them is told."""
from __future__ import annotations

import logging
import math
from collections.abc import Callable
from dataclasses import dataclass

from harness.metrics.target import Target

logger = logging.getLogger(__name__)

# How many times the figure told a break must reach to be told again.
_MUCH_WORSE = 2
# How far rounding may leave a figure short of the one it was waited for.
_ROUNDING = 1e-6


@dataclass(frozen=True)
class Break:
    """What somebody is told of a limit passed: the area it is in and its cause, as the caller names them, the target
    with its limit, the latest figure, the worst one, how many times it broke, and whether the action still runs; with
    the action itself, who asked for it, and what the caller saw of it as it passed its limit."""

    area: str
    cause: str
    target: Target
    figure: float
    worst: float
    count: int = 1
    is_running: bool = False
    action: str = ""
    asked_by: str = ""
    detail: str = ""

    @property
    def said(self) -> str:
        """The break in one sentence a person can read."""
        unit = self.target.type.unit
        still = " and still running" if self.is_running else ""
        on = f" on dataset {self.target.dataset}" if self.target.dataset else ""
        often = f"; broken {self.count} times, at worst {self._short(self.worst)} {unit}" if self.count > 1 else ""
        cause = f"; cause: {self.cause}" if self.cause else ""
        return f"{self.action or self.area}: {self._short(self.figure)} {unit}{still}, past its limit of {self.target.limit:g} {unit}{on}{often}{cause}"

    def _short(self, figure: float) -> str:
        return f"{round(figure, 3):g}"


@dataclass(frozen=True)
class WatchedWork:
    """The work a caller has watched: the node that does it and the dataset it works on, which name its target, the area
    of the product a break of it is in, and what makes it slow or large when the caller knows. The action is this one
    piece of work as a person names it, with its size, and asked_by whoever asked for it, such as a chat's id: they are
    told with a break, and two that differ in them alone are still the same break."""

    node_path: str
    dataset: str
    area: str
    cause: str = ""
    action: str = ""
    asked_by: str = ""


@dataclass(frozen=True)
class FoundCause:
    """What made an action slow or a memory large, found as it passed its limit: the cause, named the same way each
    time, what the caller saw that tells more, such as where its thread stood, and the seconds of it that are no news,
    such as a first read that comes once: the action is told so many seconds later."""

    cause: str
    detail: str = ""
    seconds_no_news: float = 0.0


class Watched:
    """One thing held to a target while it runs. It counts as one break, however often it is looked at. found answers
    what made it pass its limit, for whoever has it watched."""

    # Whether a long one that was told is never told again, its figure growing only because it goes on.
    is_told_only_once = True

    def __init__(self, target: Target | None, work: WatchedWork, found: Callable[[float], FoundCause] | None = None) -> None:
        self.target = target
        self.area = work.area
        # A caller that learns what made it slow while it runs names it here.
        self.cause = work.cause
        self.action = work.action
        self.asked_by = work.asked_by
        self.detail = ""
        # The seconds of it, as last found, that are no news: it is told so much later.
        self.seconds_no_news = 0.0
        self._found = found
        self.is_counted = False
        self.is_told = False
        # When it may be told next, once nobody could be told of it.
        self.tell_again_from = 0.0

    @property
    def key(self) -> tuple[str, str, str]:
        """What its breaks are kept as one by: its area, its cause and what its target measures."""
        return self.area, self.cause, self.target.type.name

    def find_cause(self, figure: float) -> None:
        """Name what made it reach figure, past its limit, as whoever has it watched finds it; a finder that fails is
        logged, and the break is told without a cause."""
        if self._found is None:
            return
        try:
            found = self._found(figure)
        except Exception:  # what a finder from outside raises must not end the watch
            logger.exception("could not find what made %s pass its limit", self.area)
            return
        self.cause, self.detail, self.seconds_no_news = found.cause, found.detail, found.seconds_no_news


class KeptBreaks:
    """The breaks not yet fixed, one for each area, cause and measure type. A break is told once its figure reaches
    told_from, the figure a target's breaks are told from, its limit unless a caller says more, with the seconds of it
    that are no news (*FoundCause*); and again only at twice the figure told, against its limit. Every other one adds to its count and its worst figure."""

    def __init__(self) -> None:
        self.told_from: Callable[[Target], float] = lambda target: target.limit
        self._kept: dict[tuple[str, str, str], Break] = {}
        self._told_at: dict[tuple[str, str, str], float] = {}

    @property
    def all(self) -> list[Break]:
        return list(self._kept.values())

    def note(self, watched: Watched, figure: float, is_running: bool) -> Break | None:
        """Keep figure, at or past watched's limit, and answer the break when it is to be told."""
        key = watched.key
        kept = self._kept.get(key)
        count = (kept.count if kept else 0) + (0 if watched.is_counted and kept else 1)
        watched.is_counted = True
        noted = Break(watched.area, watched.cause, watched.target, figure, max(figure, kept.worst if kept else figure), count, is_running,
                      watched.action, watched.asked_by, watched.detail)
        self._kept[key] = noted
        return noted if self._is_to_be_told(watched, figure) else None

    def of(self, watched: Watched) -> Break | None:
        """The break kept of watched's area and cause."""
        return self._kept.get(watched.key)

    def told_next_at(self, watched: Watched) -> float | None:
        """The figure at which watched, already counted, is told; none when it is not told however far it goes."""
        if watched.is_told and watched.is_told_only_once:
            return None
        told_from, told_at = self._told_from(watched), self._told_at.get(watched.key)
        if math.isinf(told_from):
            return None
        return told_from if told_at is None else max(told_from, told_at * _MUCH_WORSE * watched.target.limit)

    def not_told(self, untold: Break) -> None:
        """Nobody took untold in, so the next one of its area and cause is told."""
        self._told_at.pop((untold.area, untold.cause, untold.target.type.name), None)

    def fixed(self, area: str, cause: str) -> None:
        """Drop what was kept of cause in area, so it is told if it comes back."""
        for key in [each for each in self._kept if each[:2] == (area, cause)]:
            del self._kept[key]
            self._told_at.pop(key, None)

    def _told_from(self, watched: Watched) -> float:
        return self.told_from(watched.target) + watched.seconds_no_news

    def _is_to_be_told(self, watched: Watched, figure: float) -> bool:
        if not reaches(figure, self._told_from(watched)):
            return False
        key, times_the_limit = watched.key, figure / watched.target.limit
        told_at = self._told_at.get(key)
        if watched.is_told and watched.is_told_only_once:
            if told_at is not None:
                self._told_at[key] = max(told_at, times_the_limit)
            return False
        if told_at is not None and times_the_limit < told_at * _MUCH_WORSE - _ROUNDING:
            return False
        self._told_at[key] = times_the_limit
        watched.is_told = True
        return True


def reaches(figure: float, limit: float) -> bool:
    """Whether figure is at limit or past it, but for what rounding leaves short."""
    return figure >= limit - _ROUNDING
