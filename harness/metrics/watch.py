"""Watch: holds a running product to its speed and memory targets, and tells whoever is registered of a limit passed."""
from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Iterable

from harness.metrics.limit_break import Break, FoundCause, KeptBreaks, Watched, WatchedWork, reaches
from harness.metrics.measure_types import MEMORY, SPEED, MeasureType
from harness.metrics.target import Target
from harness.metrics.watch_clock import WatchClock

logger = logging.getLogger(__name__)

# Who is told of a break: a chat, a command line agent, a log.
Teller = Callable[[Break], None]
# How many samples in a row over its limit make memory a break: one alone is a passing high.
_SAMPLES_OVER = 3
_SAMPLED_EVERY_SECONDS = 10
# The least of its limit the watch waits before it looks again at an action whose seconds the product counts itself: one
# that stands still just under its limit would otherwise be looked at without pause.
_LOOK_AGAIN_SHARE = 0.05
# How long after nobody could be told of an action that still runs the watch tries again.
_TELL_AGAIN_SECONDS = 60


class Watch:
    """The one way in to watching a running product. It is given the targets and keeps no limit of its own: a node that
    holds no target for the dataset worked on is never told of. An area is the part of the product the break is in and
    a cause what made it, both named by the caller; the same cause in one area is told once (*KeptBreaks*), so name a
    cause the same way each time and leave out what changes, such as a time or a file's name.

    Tellers and memory reads run on the watch's own thread, so a slow one never holds the product's work; it only
    delays the next look. clock is the running product's by default; a spec hands a fake."""

    def __init__(self, targets: Iterable[Target] = (), clock: WatchClock | None = None) -> None:
        self._clock = clock or WatchClock()
        self._clock.calls(self._look)
        self._lock = threading.Lock()
        self._kept = KeptBreaks()
        self._tell: Teller | None = None
        self._to_tell: list[tuple[Watched, Break]] = []
        self._running: set[WatchedAction] = set()
        self._memories: set[WatchedMemory] = set()
        self.hold_to(targets)

    def hold_to(self, targets: Iterable[Target]) -> None:
        """Hold what starts from now on to targets, in place of the ones before; call it when a target changed."""
        self._targets = {(each.node_path, each.type, each.dataset): each for each in targets}

    def tell_with(self, tell: Teller | None) -> Teller | None:
        """Have tell(a break) tell somebody of each break to be told, or nobody for none. Answers the teller it
        replaces, so a caller that registers its own for a while can put that one back."""
        replaced, self._tell = self._tell, tell
        return replaced

    def tells_from(self, told_from: Callable[[Target], float]) -> None:
        """Tell a break only once its figure reaches told_from(its target), such as 10 seconds for a wait that stops
        somebody's work, in place of its limit. One that never reaches it is kept among the ``breaks`` and logged with
        the figure it really came to. told_from is asked at each look, so it can answer by how things stand."""
        with self._lock:
            self._kept.told_from = told_from

    def holds(self, work: WatchedWork, type: MeasureType = SPEED) -> bool:
        """Whether a target of type holds work, so a caller can have it watched some other way when none does."""
        return self._target(work, type) is not None

    def action(self, work: WatchedWork, seconds: Callable[[], float] | None = None, found: Callable[[float], FoundCause] | None = None) -> WatchedAction:
        """Start watching work, one thing somebody asked for, until its ``end``, however many calls it takes. It is told while it still runs, once it reaches its limit, or what ``tells_from`` says. seconds answers how long it has worked so far when the product counts that itself, such as the processor time of its thread; else the time that passes is counted. found answers what made it slow, asked with the seconds it has taken, as it passes its limit and, when it is told later, as it is told.

        Target: speed at most 0.05 s on dataset ten-thousand-watched-actions"""
        action = WatchedAction(self, self._target(work, SPEED), work, seconds, found)
        action.goes_on()
        return action

    def memory(self, work: WatchedWork, read: Callable[[], float | None], found: Callable[[float], FoundCause] | None = None) -> None:
        """Sample the memory of the process doing work every 10 seconds, as read answers it in MB, until read answers
        none, the process gone. It is told once three samples in a row are over the limit, with what found answers of
        what holds it then."""
        target = self._target(work, MEMORY)
        if target is None:
            return
        memory = WatchedMemory(target, work, read, found)
        memory.due = self._clock.now() + _SAMPLED_EVERY_SECONDS
        with self._lock:
            self._memories.add(memory)
        self._clock.look_by(memory.due)

    @property
    def breaks(self) -> list[Break]:
        """The breaks not yet fixed, each with its count and its worst figure."""
        with self._lock:
            return self._kept.all

    def fixed(self, area: str, cause: str = "") -> None:
        """Cause in area is fixed: drop what was kept of it, so it is told again if it comes back."""
        with self._lock:
            self._kept.fixed(area, cause)

    def _target(self, work: WatchedWork, type: MeasureType) -> Target | None:
        return self._targets.get((work.node_path, type, work.dataset))

    def _runs(self, action: WatchedAction) -> None:
        """Count action's time from now."""
        now = self._clock.now()
        with self._lock:
            if action.has_ended or action.since is not None:
                return
            action.since = now
            if action.target is None:
                return
            self._running.add(action)
            due = self._due(action, now)
        if due is not None:
            self._clock.look_by(due)

    def _stops(self, action: WatchedAction, has_ended: bool) -> None:
        """Count action's time no more: it waits on somebody else, or has ended."""
        now = self._clock.now()
        with self._lock:
            if action.has_ended:
                return
            action.counted_seconds = action.seconds_at(now)
            action.since = None
            action.has_ended = has_ended
            self._running.discard(action)
            if not has_ended or action.target is None or (action.target.met_by(action.counted_seconds) and not action.is_counted):
                return
            is_due = action.tell_again_from <= now and self._note(action, action.counted_seconds, is_running=False)
            untold = None if action.is_told else self._kept.of(action)
        if is_due:
            self._clock.look_by(now)
        if untold is not None:
            _log_untold(untold)

    def _look(self) -> float | None:
        """Look at each action and memory that is due, tell the breaks to be told, and answer when to look next."""
        self._look_at_memories()
        now = self._clock.now()
        with self._lock:
            self._note_running(now)
            to_tell, self._to_tell = self._to_tell, []
        for watched, each in to_tell:
            self._tell_of(watched, each)
        with self._lock:
            # Asked after the telling, since one nobody could be told of is due again.
            return self._next_due(now)

    def _note_running(self, now: float) -> None:
        """Keep the break of each running action past its limit at now, those told first, so what they have grown to is
        what another of their cause is compared with."""
        for action in sorted(self._running, key=lambda each: not each.is_told):
            if action.tell_again_from <= now and reaches(action.seconds_at(now), action.target.limit):
                self._note(action, action.seconds_at(now), is_running=True)

    def _next_due(self, now: float) -> float | None:
        dues = [self._due(action, now) for action in self._running] + [memory.due for memory in self._memories]
        return min((due for due in dues if due is not None), default=None)

    def _look_at_memories(self) -> None:
        now = self._clock.now()
        with self._lock:
            due = [memory for memory in self._memories if memory.due <= now]
        for memory in due:
            self._sample(memory, now)

    def _sample(self, memory: WatchedMemory, now: float) -> None:
        figure = memory.sampled(now)
        untold = None
        with self._lock:
            if figure is None:
                self._memories.discard(memory)
            elif memory.stays_over:
                is_first = not memory.is_counted
                if not self._note(memory, figure, is_running=False) and is_first:
                    untold = self._kept.of(memory)
        if untold is not None:
            _log_untold(untold)

    def _note(self, watched: Watched, figure: float, is_running: bool) -> bool:
        """Keep the break, and whether it is to be told. One told only after it passed its limit has its cause found
        again, since what holds it by then may be something else."""
        told_next_at = self._kept.told_next_at(watched) if watched.is_counted else None
        if not watched.is_counted or (told_next_at is not None and reaches(figure, told_next_at)):
            watched.find_cause(figure)
        noted = self._kept.note(watched, figure, is_running)
        if noted is not None:
            self._to_tell.append((watched, noted))
        return noted is not None

    def _due(self, action: WatchedAction, now: float) -> float | None:
        """When action, running at now, reaches the figure it is told at; none when it is told no more."""
        figure = self._kept.told_next_at(action) if action.is_counted else action.target.limit
        if figure is None:
            return None
        soonest = figure * _LOOK_AGAIN_SHARE if action.counts_its_own_seconds else 0.0
        return max(now + max(soonest, figure - action.seconds_at(now)), action.tell_again_from)

    def _tell_of(self, watched: Watched, told: Break) -> None:
        """Tell the registered teller. One that fails is logged and stops nothing. Nobody heard of this break, so the
        next one of its cause is told, and watched itself again a minute later when it still runs: a call that hangs
        while no chat is open is told once one is."""
        try:
            if self._tell is not None:
                self._tell(told)
                return
        except Exception:  # whatever a teller from outside raises must not end the watch
            logger.exception("could not tell anybody of a limit passed: %s", told.said)
        with self._lock:
            self._kept.not_told(told)
            watched.is_told = False
            watched.tell_again_from = self._clock.now() + _TELL_AGAIN_SECONDS


def _log_untold(untold: Break) -> None:
    logger.warning("over a limit, with no message sent: %s", untold.said)


class WatchedAction(Watched):
    """One thing somebody asked for, however many calls it takes: the seconds the product itself worked on it. Say
    ``waits`` when it waits on somebody else, such as an agent thinking or a person answering, and ``goes_on`` when the
    product works on it again."""

    def __init__(self, watch: Watch, target: Target | None, work: WatchedWork, seconds: Callable[[], float] | None = None,
                 found: Callable[[float], FoundCause] | None = None) -> None:
        super().__init__(target, work, found)
        self._watch = watch
        self._seconds = seconds
        self.counted_seconds = 0.0
        self.since: float | None = None
        self.has_ended = False

    def seconds_at(self, now: float) -> float:
        """The seconds the product has worked on it by now, as it counts them itself or as the watch's clock does."""
        if self._seconds is not None:
            return self._seconds()
        return self.counted_seconds + (now - self.since if self.since is not None else 0.0)

    @property
    def counts_its_own_seconds(self) -> bool:
        return self._seconds is not None

    def waits(self) -> None:
        """It waits on somebody else from now: count no time until it ``goes_on``."""
        self._watch._stops(self, has_ended=False)

    def goes_on(self) -> None:
        self._watch._runs(self)

    def end(self) -> None:
        """It is done, or given up. It lets go of what counted its seconds and found its cause, which often hold the
        work itself: the cdd server kept every answer it ever gave that way."""
        self._watch._stops(self, has_ended=True)
        self._seconds = self._found = None


class WatchedMemory(Watched):
    """A process's memory, sampled while it runs."""

    is_told_only_once = False

    def __init__(self, target: Target, work: WatchedWork, read: Callable[[], float | None], found: Callable[[float], FoundCause] | None = None) -> None:
        super().__init__(target, work, found)
        self._read = read
        self._samples_over = 0
        self.due = 0.0

    @property
    def stays_over(self) -> bool:
        return self._samples_over >= _SAMPLES_OVER

    def sampled(self, now: float) -> float | None:
        """The memory as it is now, in MB; none when the process is gone or cannot be read, which is logged."""
        self.due = now + _SAMPLED_EVERY_SECONDS
        try:
            figure = self._read()
        except Exception:  # what a reader from outside raises must not end the watch
            logger.exception("could not read the memory of %s, so it is watched no more", self.area)
            return None
        if figure is None or self.target.met_by(figure):
            # Under its limit again: the next time it stays over is another break.
            self._samples_over = 0
            self.is_counted = False
        else:
            self._samples_over += 1
        return figure
