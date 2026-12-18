"""CardStrategy and StrategyInHand - the strategy a card of the prompt queue names, kept in front of the lead as it cuts
cards and of the robot each card is handed to (story Cut Cards With Strategy In Hand). A card names its strategy on a
line of its own starting ``Strategy: <name>``, as the planning guide asks."""
from __future__ import annotations

import re
from functools import cached_property
from typing import TYPE_CHECKING

from cdd_guidance.practices.kanban.strategy import Strategies, Strategy, StrategyNotKept, StrategyReadings

if TYPE_CHECKING:
    from tools.prompt_queue.prompt_queue import Item

# How a card names its strategy: a line of its text starting "Strategy: bug-fix", the name as the strategy's file has it.
# The words inside a sentence, such as a card about how strategies are read, name none.
_STRATEGY_NAMED = re.compile(r"^[ \t]*Strategy:[ \t]*([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)", re.IGNORECASE | re.MULTILINE)
# The robot whose area the cards on no robot are: the lead keeps them, as it keeps its own small cards.
_LEAD_AREA = "lead"


class CardStrategy:
    """The strategy one card's text names: the name as written, and the strategy CDD keeps by that name, none when the
    card names none or one CDD does not keep."""

    def __init__(self, text: str, strategies: Strategies) -> None:
        found = _STRATEGY_NAMED.search(text)
        self._named = found.group(1).casefold() if found else ""
        self._strategies = strategies

    @property
    def named(self) -> str:
        """The name the card gives, in lower case; empty when it gives none."""
        return self._named

    @cached_property
    def strategy(self) -> Strategy | None:
        """The strategy CDD keeps by the name the card gives, read once; none when it keeps none of that name."""
        return self._strategies.load(self._named) if self._named in self._strategies.names else None

    @property
    def name(self) -> str:
        """The name of the strategy CDD keeps for the card; empty when it keeps none of the name the card gives."""
        return self.strategy.name if self.strategy else ""

    @property
    def file(self) -> str:
        """The whole path of the strategy's file; empty when CDD keeps no strategy of the card's."""
        return str(self.strategy.file) if self.strategy else ""

    @property
    def not_found(self) -> str:
        """What the card's robot is told when the name the card gives is no strategy CDD keeps, such as bugfix: that it
        was not found, and the strategies there are; empty when the card names none or one CDD keeps."""
        return str(StrategyNotKept(self._named, self._strategies.names)) if self._named and not self.strategy else ""


class StrategyInHand:
    """What the queue answers of the strategies of the cards a call just cut, so the lead cuts them with the strategy
    in front of it: each strategy's Cards and Rules unless the chat holds it in hand (*StrategyReadings.is_in_hand*),
    and then its name and file alone, the Cards and Rules given counting as read; for a strategy that asks what to do
    before a second card, the open cards of it the same robot already holds; and, for a card naming no strategy CDD
    keeps, to name one."""

    def __init__(self, readings: StrategyReadings, strategies: Strategies | None = None) -> None:
        self._readings = readings
        self._strategies = strategies or Strategies()

    def said_of(self, made: list[Item], held: list[Item]) -> str:
        """The words for the cards made, among held, every card on the queue with them, one paragraph for each
        strategy they name and one for the cards that name none."""
        named = {card.id: CardStrategy(card.text, self._strategies) for card in made}
        strategies = list({found.name: found.strategy for found in named.values() if found.strategy}.values())
        unnamed = [card for card in made if not named[card.id].strategy]
        parts = [self._strategy_part(strategy, [card for card in made if named[card.id].name == strategy.name], held) for strategy in strategies]
        if unnamed:
            parts.append(self._unnamed_part(unnamed, named))
        return "\n\n".join(parts)

    def _strategy_part(self, strategy: Strategy, made: list[Item], held: list[Item]) -> str:
        """The words for the cards made that name strategy: its name and file alone while the chat holds it in hand,
        else its Cards and Rules, which the chat holds in hand from then on; then any second card of it in one robot's
        area."""
        cards = ", ".join(f"[{card.id}]" for card in made)
        if self._readings.is_in_hand(strategy):
            told = f"Strategy {strategy.name} for {cards}, in hand since this chat read it or was given it: {strategy.file}"
        else:
            self._readings.read(strategy.name)
            told = (f"Strategy {strategy.name} for {cards}, not in hand in this chat since it started or since its file "
                    f"last changed. Its Cards and Rules follow; read it whole with queue-planning.strategy(name="
                    f"\"{strategy.name}\", chat=...) when you need more, as later cards of it are answered with its name and "
                    f"file alone.\n\n{strategy.cards_and_rules}")
        return "\n\n".join([told, *self._second_cards(strategy, made, held)])

    def _second_cards(self, strategy: Strategy, made: list[Item], held: list[Item]) -> list[str]:
        """For a strategy that asks what to do before a second card, each robot's area that now holds two or more open
        cards of it, one made by this call: those cards and what the strategy asks."""
        if not strategy.before_second_card:
            return []
        said = []
        for area in dict.fromkeys(_area_of(card) for card in made):
            open_cards = [card for card in held if _area_of(card) == area and not card.is_done and CardStrategy(card.text, self._strategies).name == strategy.name]
            if len(open_cards) > 1:
                listed = "\n".join(f"- [{card.id}] {card.title}" for card in open_cards)
                said.append(f"{area} now holds {len(open_cards)} open {strategy.name} cards:\n{listed}\nBefore a second card: {strategy.before_second_card}")
        return said

    def _unnamed_part(self, unnamed: list[Item], named: dict[str, CardStrategy]) -> str:
        """The words for the cards naming no strategy CDD keeps: name one, from those CDD keeps."""
        lines = [f"- [{card.id}] {card.title}: " + (f"names the strategy {named[card.id].named}, which CDD does not keep" if named[card.id].named else "names no strategy")
                 for card in unnamed]
        return ("\n".join(lines) + f"\nName each card's strategy on a line of its text, Strategy: <name>, with item.edit, one of: "
                f"{', '.join(self._strategies.names)}. queue-planning.strategies says when each fits.")


def _area_of(card: Item) -> str:
    """The robot whose code area the card is in, by its name in lower case; the lead's for a card on no robot."""
    return card.robot.strip().casefold() or _LEAD_AREA
