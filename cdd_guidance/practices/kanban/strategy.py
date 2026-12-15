"""Strategy - a way of working that fits one kind of goal: who does the work, which cards there are, which practices
their steps use, and what the person checks. Each one is a markdown file, so a new strategy is a new file and no code."""
from __future__ import annotations

import re
from pathlib import Path

# The folder of the strategies CDD keeps, beside this module so they ship with CDD.
STRATEGIES = Path(__file__).parent / "strategies"
# How a strategy's file opens the line saying when it fits.
_WHEN_IT_FITS = "When it fits"
# How it opens the line saying which increment of the story map its work is delivered in.
_INCREMENT = "Increment"
_BOTS = "Bots"
_CHANGE = "Change strategy when"
# The headings every strategy has, in the order its file gives them.
_HEADINGS = ("Context", _BOTS, "Cards", "Practices", "Tests", "Checks", "Rules", _CHANGE)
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
