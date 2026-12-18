"""Strategy - a way of working that fits one kind of goal: who does the work, which cards there are, which practices
their steps use, and what the person checks. Each one is a markdown file, so a new strategy is a new file and no code."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from harness.chat.chat import CHATS_FOLDER
from harness.installation.json_file import JsonFile

# The folder of the strategies CDD keeps, beside this module so they ship with CDD.
STRATEGIES = Path(__file__).parent / "strategies"
# How a strategy's file opens the line saying when it fits.
_WHEN_IT_FITS = "When it fits"
# How it opens the line saying which increment of the story map its work is delivered in.
_INCREMENT = "Increment"
# How it opens the line saying what to do before a second card of it is cut for one area, such as bug-fix's ask to find
# the causes first; a strategy without one cuts cards with no such check.
_BEFORE_SECOND_CARD = "Before a second card"
_CARDS = "Cards"
_RULES = "Rules"
_BOTS = "Bots"
_CHANGE = "Change strategy when"
# The headings every strategy has, in the order its file gives them.
_HEADINGS = ("Context", _BOTS, _CARDS, "Practices", "Tests", "Checks", _RULES, _CHANGE)
# A link to another strategy's file, which lies in the same folder.
_STRATEGY_LINK = re.compile(r"\]\(([\w-]+)\.md\)")


class StrategyNotKept(LookupError):
    """A strategy asked for by a name no strategy file has."""

    def __init__(self, name: str, names: list[str]) -> None:
        super().__init__(f"no strategy is called {name}; the strategies are {', '.join(names)}")
        self.name = name
        self.names = names


class StrategyPartsMissing(ValueError):
    """A strategy file that leaves out a part the lead needs, such as who does the work."""

    def __init__(self, file: Path, parts: list[str]) -> None:
        super().__init__(f"the strategy in {file} leaves out: {', '.join(parts)}")
        self.file = file
        self.parts = parts


class BotSetup:
    """Who does one part of a strategy's work, the lead alone or a number of bots, as the strategy words it. The part is
    empty when one setup does the whole of the work."""

    def __init__(self, when: str, bots: str) -> None:
        self._when = when
        self._bots = bots

    def __str__(self) -> str:
        return f"{self._when}: {self._bots}" if self._when else self._bots


class Strategy:
    """A way of working that fits one kind of goal, read from the text of its markdown file. One that leaves a part
    out is refused, because the lead would suggest it without saying who does the work or what the person checks."""

    def __init__(self, file: Path, text: str) -> None:
        self._file = file
        self._text = text
        missing = [line for line in (_WHEN_IT_FITS, _INCREMENT) if not self._line(line)]
        missing += [heading for heading in _HEADINGS if not self.part(heading)]
        if missing:
            raise StrategyPartsMissing(file, missing)

    @property
    def file(self) -> Path:
        return self._file

    @property
    def text(self) -> str:
        """Everything its file says."""
        return self._text

    @property
    def name(self) -> str:
        """Its file's name, such as bug-fix."""
        return self._file.stem

    @property
    def when_it_fits(self) -> str:
        return self._line(_WHEN_IT_FITS)

    @property
    def increment(self) -> str:
        """Which increment of the story map its stories are delivered in, so the thin slice is tracked there."""
        return self._line(_INCREMENT)

    @property
    def before_second_card(self) -> str:
        """What to do before a second card of it is cut for an area that holds one open, such as finding the causes
        first; empty when it asks nothing."""
        return self._line(_BEFORE_SECOND_CARD)

    @property
    def cards_and_rules(self) -> str:
        """Its Cards and its Rules, after the whole path of its file: what the lead keeps in front of it while it cuts
        cards of it."""
        return f"File: {self._file}\n\n## {_CARDS}\n{self.part(_CARDS)}\n\n## {_RULES}\n{self.part(_RULES)}"

    @property
    def bot_setups(self) -> list[BotSetup]:
        """Who does each part of the work, in the order the work goes."""
        lines = self.part(_BOTS).splitlines()
        table = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines if line.startswith("|")]
        if not table:
            return [BotSetup("", lines[0])]
        return [BotSetup(when, bots) for when, bots in table[2:]]  # after the table's heading and its dashes

    @property
    def next_names(self) -> list[str]:
        """The strategies to change to when the work no longer fits: those its file links, in order, each once."""
        return list(dict.fromkeys(_STRATEGY_LINK.findall(self.part(_CHANGE))))

    @property
    def brief(self) -> str:
        """Its name, when it fits, its increment, and who does each part of the work."""
        return "\n".join([f"- {self.name}: {self.when_it_fits}", f"  - {_INCREMENT}: {self.increment}", *(f"  - {setup}" for setup in self.bot_setups)])

    def part(self, heading: str) -> str:
        """What it says under heading, such as Cards; empty when it has no such heading."""
        found = re.search(rf"^## {re.escape(heading)}[ \t]*\n(.*?)(?=^## |\Z)", self._text, re.MULTILINE | re.DOTALL)
        return found.group(1).strip() if found else ""

    @property
    def changed_at(self) -> datetime:
        """When its file last changed, so a chat that read it before then no longer holds it in hand."""
        return datetime.fromtimestamp(self._file.stat().st_mtime, timezone.utc)

    def _line(self, opening: str) -> str:
        """What its line opening with the bold words opening says; empty when it has no such line."""
        found = re.search(rf"^\*\*{re.escape(opening)}:\*\*[ \t]*(\S.*)$", self._text, re.MULTILINE)
        return found.group(1).strip() if found else ""


class Strategies:
    """The strategies CDD keeps, one markdown file each in one folder."""

    def __init__(self, folder: Path = STRATEGIES) -> None:
        self._folder = folder

    @property
    def names(self) -> list[str]:
        """The name of every strategy, in alphabetical order."""
        return sorted(path.stem for path in self._folder.glob("*.md"))

    def load(self, name: str) -> Strategy:
        """The strategy called name; a name no file has is refused, naming those there are."""
        if name not in self.names:
            raise StrategyNotKept(name, self.names)
        file = self._folder / f"{name}.md"
        return Strategy(file, file.read_text(encoding="utf-8"))

    def every(self) -> list[Strategy]:
        return [self.load(name) for name in self.names]


class ChatIdNotAnId(ValueError):
    """A chat id that is a path, or empty, which would read or write outside the chats folder."""

    def __init__(self, chat: str) -> None:
        super().__init__(f"{chat!r} is not a chat id")
        self.chat = chat


# What a chat id never holds, so the folder it names stays inside the chats folder.
_PATH_MARKS = ("/", "\\", ":", "..")
# The file in a chat's folder that keeps when the chat last read each strategy.
READINGS_FILE = "strategies-read.json"


class StrategyReadings:
    """When one chat last read each strategy, or was given its Cards and Rules by the prompt queue, kept in the chat's
    folder, so the queue can tell whether the lead holds the strategy of a card in hand as it cuts the card, and gives
    it once, not with every card."""

    def __init__(self, folder: Path) -> None:
        self._file = JsonFile(folder / READINGS_FILE)

    @classmethod
    def of_chat(cls, chat: str) -> StrategyReadings:
        """The readings of the chat whose id is chat, in its folder of the chats folder. An empty id, or one holding a
        folder separator, a drive or two dots, is refused, so nothing is written outside the chats folder."""
        if not chat.strip() or any(mark in chat for mark in _PATH_MARKS):
            raise ChatIdNotAnId(chat)
        return cls(CHATS_FOLDER.path / chat)

    def read(self, name: str) -> None:
        """Keep that the chat read the strategy called name now, with queue-planning.strategy or in the queue's answer
        giving its Cards and Rules."""
        with self._file.held():
            self._file.write({**self._file.read(), name: datetime.now(timezone.utc).isoformat()})

    def is_in_hand(self, strategy: Strategy) -> bool:
        """Whether the chat holds strategy in hand: it read it, or was given its Cards and Rules, since the strategy's
        file last changed and since the chat started (*forget*)."""
        read = self._file.read().get(strategy.name)
        return bool(read) and datetime.fromisoformat(read) >= strategy.changed_at

    def forget(self) -> None:
        """The chat started again, after a restart, a plugin reload or an /mcp reconnect: it holds no strategy in hand,
        so the next card of each strategy brings its Cards and Rules again."""
        with self._file.held():
            self._file.write({})
