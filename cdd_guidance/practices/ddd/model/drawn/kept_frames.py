"""KeptFrames. The frames of an aggregate view drawn again over the drawing as it is, each made taller for the cards it
takes in, so a class added to an aggregate, or moved into it from another, is drawn inside that aggregate's frame."""

from __future__ import annotations

from dataclasses import dataclass

from harness.whiteboard import Box


@dataclass(frozen=True)
class AggregateFrame:
    """The frame drawn round an aggregate's cards, inside the frame of its bounded context, each named by its id."""

    frame: str
    context: str
    cards: tuple[str, ...]


@dataclass(frozen=True)
class FrameRoom:
    """The room a format leaves between a frame and what it holds: on every side, above for its title, and between
    two cards."""

    side: float
    top: float
    gap: float


class KeptFrames:
    """*KeptFrames* are the frames of a drawing where held, the box of each cell by its id, has them, with the cards
    each now holds in the boxes the render drew (drawn). Every card stays where the drawing had it, but one its own
    frame does not hold while another's does, such as a class moved to another aggregate: that one, and a card the
    drawing has none of, stand below the cards their frame already holds (``moved``)."""

    def __init__(self, frames: list[AggregateFrame], held: dict[str, Box], drawn: dict[str, Box], room: FrameRoom) -> None:
        self._frames = [each for each in frames if each.frame in held]
        self._held = held
        self._drawn = drawn
        self._room = room
        self._boxes = {name: held[name] for each in self._frames for name in (each.context, each.frame, *each.cards) if name in held}

    def moved(self) -> dict[str, Box]:
        """Where each card taken in, each frame made taller for it and each cell moved to make room now stands, by its
        id; nothing when every card was in its frame."""
        for each in self._frames:
            taken_in = [card for card in each.cards if card in self._drawn and self._is_taken_in(each, card)]
            if taken_in:
                self._stand_in(each, taken_in)
        return {name: box for name, box in self._boxes.items() if self._held.get(name) != box}

    def _is_taken_in(self, frame: AggregateFrame, card: str) -> bool:
        """Whether frame holds card for the first time: the drawing has none of it, or has it in another's frame."""
        box = self._held.get(card)
        if box is None:
            return True
        return not self._held[frame.frame].holds(box) and any(self._held[each.frame].holds(box) for each in self._frames)

    def _stand_in(self, frame: AggregateFrame, cards: list[str]) -> None:
        """Stand cards one below another under those the frame holds, and make it and its context's frame taller."""
        around = self._boxes[frame.frame]
        staying = [self._boxes[card] for card in frame.cards if card not in cards and card in self._boxes]
        left = min((box.x for box in staying), default=around.x + self._room.side)
        top = max((box.y + box.h + self._room.gap for box in staying), default=around.y + self._room.top)
        for card in cards:
            box = Box(left, top, self._drawn[card].w, self._drawn[card].h)
            self._boxes[card] = box
            top += box.h + self._room.gap
            around = self._round(around, box)
        beside = [[each.frame, *each.cards] for each in self._frames if each.context == frame.context and each is not frame]
        self._grow(frame.frame, around, beside)
        if frame.context in self._boxes:
            inside = [each for each in self._frames if each.context == frame.context]
            context = self._boxes[frame.context]
            for each in inside:
                context = self._round(context, self._boxes[each.frame])
            others = dict.fromkeys(each.context for each in self._frames if each.context != frame.context)
            self._grow(frame.context, context, [[other, *(name for each in self._frames if each.context == other for name in (each.frame, *each.cards))] for other in others])

    def _round(self, frame: Box, held: Box) -> Box:
        """frame, made larger where held, with its room, reaches past it."""
        left, top = min(frame.x, held.x - self._room.side), min(frame.y, held.y - self._room.top)
        right = max(frame.x + frame.w, held.x + held.w + self._room.side)
        bottom = max(frame.y + frame.h, held.y + held.h + self._room.side)
        return Box(left, top, right - left, bottom - top)

    def _grow(self, frame: str, grown: Box, others: list[list[str]]) -> None:
        """Make frame grown. When it then covers one of others, each a frame and all it holds, every one that stood
        below it moves down by as much as it grew."""
        before = self._boxes[frame]
        self._boxes[frame] = grown
        standing = [each for each in others if each[0] in self._boxes]
        if not any(grown.overlaps(self._boxes[each[0]]) for each in standing):
            return
        downward = grown.y + grown.h - before.y - before.h
        for each in standing:
            if self._boxes[each[0]].y >= before.y + before.h:
                self._boxes.update({name: self._boxes[name].shifted(0, downward) for name in each if name in self._boxes})
