"""The bot a ticket or a backlog item is given to, kept among its tags as the word `bot:<name>`, such as `bot:Patterns`."""

from __future__ import annotations

_BOT_TAG = "bot:"


def bot_of(tags: list[str]) -> str:
    """The bot the first tag naming one names; empty when none does."""
    return next((bot for tag in tags if tag.startswith(_BOT_TAG) and (bot := tag[len(_BOT_TAG):].strip())), "")


def with_bot(tags: list[str], bot: str) -> list[str]:
    """tags with bot as the one bot they name, after every other tag; with none when bot is empty."""
    others = [tag for tag in tags if not tag.startswith(_BOT_TAG)]
    return [*others, f"{_BOT_TAG}{bot.strip()}"] if bot.strip() else others
