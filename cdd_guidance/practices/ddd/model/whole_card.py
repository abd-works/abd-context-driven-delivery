"""A block's card as a person keeps it: the card a render of the document writes, and the words no part of the block says,
such as a note, a to-do list or a code block among its members or below them. An edit that takes the whole card out or
to another aggregate takes those words along, so none is left under the card above, where it would say something of
another block (card 593fe059c14b)."""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import TYPE_CHECKING

from cdd_guidance.practices.ddd.model.card_node_lines import ends_card
from harness.graph.location import Location
from harness.graph.node_lines import NodeLines

if TYPE_CHECKING:
    from harness.graph.graph import Node

_FENCE = re.compile(r"\s*(```|~~~)")
# A rule across the page, which parts what is above it from what is below; three dashes open no part of a card.
_RULE = re.compile(r"\s*(?:-{3}|\*{3,}|_{3,})\s*$")


class WholeCard:
    """*WholeCard* is the card of node, a building block or an event, in file, a document that describes the domain; no
    card when the document draws none for it."""

    def __init__(self, node: Node, file: str) -> None:
        self._node = node
        self._file = file
        sections = node.practice.reading.sections_of(file)
        card = sections.card_at(node.path)
        self._line = card.line if card is not None else 0
        # The card as a render writes it, and as the document holds it.
        self._rendered = _without_blank_end(sections.map.card_rendered(card)) if card is not None else []
        self._held = self._lines_held() if card is not None else []

    @property
    def _all_lines(self) -> list[str]:
        reading = self._node.practice.reading
        return [line.rstrip("\r\n") for line in reading.graph.file_texts.of(reading.root / self._file)]

    def _lines_held(self) -> list[str]:
        """Its lines from its heading to the next card, the aggregate's own lines or a rule below it."""
        held: list[str] = []
        is_fenced = False
        for line in self._all_lines[self._line - 1:]:
            if held and not is_fenced and ends_card(line):
                break
            is_fenced ^= _FENCE.match(line) is not None
            held.append(line)
        held = _without_blank_end(held)
        while not is_fenced and held and _RULE.match(held[-1]):
            held = _without_blank_end(held[:-1])
        return held

    @property
    def words(self) -> list[str]:
        """Each line on it that no part of the block says, with its line in the document."""
        said = {_plain(line) for line in self._rendered}
        opcodes = SequenceMatcher(None, self._rendered, self._held, autojunk=False).get_opcodes()
        own = [at for tag, _start, _end, start, end in opcodes if tag != "equal" for at in range(start, end)]
        return [f"{self._file} line {self._line + at}: {self._held[at].strip()}" for at in own if self._held[at].strip() and _plain(self._held[at]) not in said]

    def written_plain(self) -> None:
        """Write it as a render does, so the edit of the document finds each of its lines."""
        self._write_over(self._line, self._held, self._rendered)

    def words_put_back(self) -> None:
        """Once the edit moved it, write it at its new place as the person wrote it."""
        reading = self._node.practice.reading
        card = reading.sections_of(self._file).card_at(self._node.path)
        if card is not None and self._held != self._rendered:
            self._write_over(card.line, self._rendered, self._held)
            reading.sections_read_again(self._file, {self._node.path})

    def _write_over(self, line: int, held: list[str], written: list[str]) -> None:
        if held != written:
            texts = self._node.practice.reading.graph.file_texts
            NodeLines(self._node, texts, Location(self._file, line, line + len(held) - 1)).write_over(written)


def _plain(line: str) -> str:
    return re.sub(r"[\s*_`]", "", line)


def _without_blank_end(lines: list[str]) -> list[str]:
    last = next((at for at in range(len(lines), 0, -1) if lines[at - 1].strip()), 0)
    return lines[:last]
