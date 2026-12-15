"""Who hears of a wait that stops work, or of the server out of memory, while the cdd server runs: the
person, in the chat bar, with a card for the performance robot of that chat to find the cause, or the chat itself when
its queue has no such robot."""
from __future__ import annotations

import json
import math
import time
from collections.abc import Callable
from pathlib import Path

from harness.installation.json_file import JsonFile, JsonFileUnreadable
from harness.mcp.cdd_home import CddHome
from harness.metrics.limit_break import Break
from harness.metrics.measure_types import MEMORY, SPEED
from harness.metrics.target import Target
from harness.process.process_memory import machine_free_megabytes

_CHECKOUT = Path(__file__).resolve().parents[3]
# The word a robot that diagnoses slow or large work has in its name or its theme.
_PERFORMANCE = "performance"


# The causes already told, in the CDD home, so a server that starts again does not tell each of them again.
_TOLD_FILE = "stops-told.json"
# A cause that stayed away this long and comes back is told again.
_SECONDS_AWAY = 24 * 3600
# A wait this long stops the work of whoever asked, whatever its limit. The person, 2026-12-15: a call or a memory just
# over its limit gets no card and no message.
_STOPS_WORK_SECONDS = 30
# With less than this left to give, less than one more repository takes, the machine is out of memory.
_OUT_OF_MEMORY_MEGABYTES = 500


class BreaksToldUnreadable(JsonFileUnreadable):
    def message(self, path: Path, cause: Exception) -> str:
        return f"{path} does not hold the limits passed already told as a JSON object ({cause}): delete it, and each is told once more"


class BreaksTold:
    """Tells each break that stops work (``told_from``) once to the chat whose call it was, or, once that
    chat is closed and for the server's own memory, to another live chat, one working on CDD's checkout first. The chat
    bar shows it as it shows a failed write, with its Fix button. One cause has one diagnosis: a card at the bottom of the queue, for its performance robot, or the chat's own fix when its queue has none. A cause
    told stays told, however much worse it gets and when the server starts again, until it is fixed or has stayed away
    a day. folder keeps what was told, the CDD home by default; clock reads the time of day, and free_megabytes the
    memory the machine can still give."""

    def __init__(self, folder: Path | None = None, clock: Callable[[], float] = time.time,
                 free_megabytes: Callable[[], float | None] = machine_free_megabytes) -> None:
        self._folder = folder
        self._clock = clock
        self._free_megabytes = free_megabytes

    def told_from(self, target: Target) -> float:
        """The figure a break of target is told from: a wait once it has really lasted 30 seconds, or its limit when
        that is longer; memory only while the machine has none left to give, whatever the figure. A smaller overrun is
        no news: the watch keeps it and logs it."""
        if target.type is not MEMORY:
            return max(target.limit, _STOPS_WORK_SECONDS)
        free = self._free_megabytes()
        return target.limit if free is not None and free < _OUT_OF_MEMORY_MEGABYTES else math.inf

    def tell(self, told: Break) -> None:
        """Raises ChatNotConnectedError when no chat is live to hear it, so the watch tells the next break of its cause."""
        from harness.chat.chat import Chat, ChatNotConnectedError

        chat = self._chat_for(told)
        if not chat:
            raise ChatNotConnectedError(chat)
        failure, context = self._failure(told), self._context(told)
        if self._was_told(chat, told):
            return
        # The card is kept before the failure is shown, so the chat that reads the failure finds it being fixed.
        robot = self._carded(chat, told, failure, context)
        if robot:
            self._report_fixing(failure, told, f"the robot {robot} has a card to find the cause")
        Chat.load(chat).send("failure", json.dumps({"failure": failure, "context": context}))
        self._keep_told(told, failure)

    def _was_told(self, chat: str, told: Break) -> bool:
        """Whether the person has heard of this cause: it was told within a day, by this server or one before it, and is
        not fixed."""
        title = self._title(told)
        kept = self._told_file.read().get(title)
        if kept is None or self._clock() - kept["at"] > _SECONDS_AWAY or self._is_fixed(chat, title, kept["failure"]):
            return False
        self._keep_told(told, kept["failure"])
        return True

    @staticmethod
    def _is_fixed(chat: str, title: str, failure: str) -> bool:
        """Whether the cause was fixed since: its card is done, or the chat says its failure is fixed."""
        from tools.error_display.failure_fix import FIXING, FailureFixes
        from tools.prompt_queue.prompt_queue import Queue

        cards = [item.is_done for item in Queue.of_chat(chat).prompts if item.title == title]
        return all(cards) if cards else FailureFixes().of(failure).get("state", FIXING) != FIXING

    def _keep_told(self, told: Break, failure: str) -> None:
        file = self._told_file
        with file.held():
            file.write({**file.read(), self._title(told): {"failure": failure, "at": self._clock()}})

    @property
    def _told_file(self) -> JsonFile:
        return JsonFile((self._folder or CddHome().folder) / _TOLD_FILE, BreaksToldUnreadable)

    @staticmethod
    def _chat_for(told: Break) -> str:
        """The chat that asked, while it is live; else a live one, working on CDD's checkout first and with a turn
        running first; empty when none is live."""
        from harness.chat.chat import Chat, Chats

        if told.asked_by and Chat.load(told.asked_by).is_connected:
            return told.asked_by
        live = sorted(Chats.load().list(), key=lambda chat: (not chat.folder or Path(chat.folder).resolve() != _CHECKOUT, not chat.is_busy))
        return live[0].id if live else ""

    @staticmethod
    def _failure(told: Break) -> str:
        """What the person reads: the action with its size, how long or how much, and the limit."""
        unit, verb = told.target.type.unit, "took" if told.target.type is SPEED else "is at"
        still = " and is still running" if told.is_running else ""
        return f"{told.action or told.area} {verb} {_short(told.figure)} {unit}{still}; its limit is {_short(told.target.limit)} {unit}"

    @staticmethod
    def _context(told: Break) -> str:
        unit = told.target.type.unit
        times = "once" if told.count == 1 else f"{told.count} times, at worst {_short(told.worst)} {unit}"
        return " ".join(part for part in (
            f"What slowed it: {told.cause}." if told.cause else "",
            f"It passed this limit {times} since the cdd server started.",
            told.detail,
            f"The limit is written in {told.target.source or told.target.node_path}, at {told.target.node_path}, for dataset {told.target.dataset}.",
            "Find the cause from a profile before changing anything (the Performance overlay's rule targets-watched-while-running): "
            + ("count what the server process above holds, by kind of object. Never raise the limit." if told.target.type is MEMORY
               else "py-spy dump --pid with the server process above shows where each thread stands. Never raise the limit and never only retry."),
        ) if part)

    def _carded(self, chat: str, told: Break, failure: str, context: str) -> str:
        """Put a card for this cause at the bottom of chat's queue, for the performance robot on it, unless one is there
        and not done. Answers the robot's name; empty when the queue is off or has no such robot."""
        from tools.prompt_queue.prompt_queue import Queue

        queue = Queue.of_chat(chat)
        if not queue.is_kept or not queue.is_on:
            return ""
        robots = [bot for bot in queue.bots if not bot.is_paused]
        robot = next((bot.name for bot in robots if _PERFORMANCE in bot.name.casefold()), "") or next((bot.name for bot in robots if _PERFORMANCE in bot.theme.casefold()), "")
        title = self._title(told)
        if not robot or any(item.title == title and not item.is_done for item in queue.prompts):
            return robot
        steps = [
            {"text": "Find the cause from a profile, with the smallest example that shows it", "state": "pending"},
            {"text": "Fix it with a failing example first, and name the profile in the commit", "state": "pending"},
        ]
        queue.new_bot(robot, "", [{"text": f"{failure}. {context}", "title": title, "steps": steps}])
        return robot

    @staticmethod
    def _title(told: Break) -> str:
        """The same for each break of one cause in one area, so one card stands for them all."""
        return f"Over the limit in {told.area}: {told.cause or 'find the cause'}"

    @staticmethod
    def _report_fixing(failure: str, told: Break, note: str) -> None:
        from tools.error_display.failure_fix import FIXING, FailureFixes

        FailureFixes().report(failure, FIXING, told.cause, note)


def _short(figure: float) -> str:
    """The figure to at most two decimals, with no zeros left at its end."""
    return f"{round(figure, 2):g}" if figure < 1000 else f"{figure:,.0f}"
