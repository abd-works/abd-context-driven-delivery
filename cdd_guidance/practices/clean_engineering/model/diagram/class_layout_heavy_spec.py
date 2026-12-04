"""A large class diagram page whose arrows run across the whole page, as a domain model's associations between far-apart
aggregates do: routing it must finish in seconds, since a render waits for it and a render the cdd server runs holds
the server's restart until it ends. On a page that dense every way across crosses other arrows, so a search that
weighs every way as carefully as a short arrow's walks most of the page for each long arrow and takes minutes."""

import time

from expects import be_below, be_true, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.diagram.class_layout import ArrowRouter, DiagramArrow
from cdd_guidance.practices.clean_engineering.model.diagram.diagram_node import DiagramClass
from harness.whiteboard import Box

ROWS, COLUMNS = 3, 40
# Cards a row apart and a column apart, as a laid-out page spaces them.
COLUMN_SPACING, ROW_SPACING = 300, 240
PAGE_LONG_ARROWS = 4
# Long enough for a loaded machine; the careful search took several times this on the same page.
ROUTING_SECONDS = 4.0


def _card(name: str, x: int, y: int) -> DiagramClass:
    card = DiagramClass(name=name)
    card.cell_id, card.group, card.geometry = name, "domain", Box(x, y, 200, 100)
    return card


def _page() -> tuple[list[DiagramClass], list[DiagramArrow]]:
    """Rows of cards each joined to its neighbours, and arrows from the first column to the last, across every other."""
    name = lambda row, column: f"Class{row}x{column}"
    cards = [_card(name(row, column), 60 + COLUMN_SPACING * column, 60 + ROW_SPACING * row) for row in range(ROWS) for column in range(COLUMNS)]
    arrows = [DiagramArrow(name(row, column), name(row, column + 1), "association") for row in range(ROWS) for column in range(COLUMNS - 1)]
    arrows += [DiagramArrow(name(row, column), name(row + 1, column), "association") for row in range(ROWS - 1) for column in range(COLUMNS)]
    arrows += [DiagramArrow(name(0, column), name(ROWS - 1, COLUMNS - 1 - column), "association") for column in range(PAGE_LONG_ARROWS)]
    return cards, arrows


with description("a large class diagram page whose arrows run across the whole page") as self:
    with context("routed"):
        with before.all:
            cards, self.arrows = _page()
            started = time.perf_counter()
            ArrowRouter(cards, self.arrows).route()
            self.seconds = time.perf_counter() - started

        with it("should route every arrow"):
            expect(all(arrow.routed for arrow in self.arrows)).to(be_true)

        with it("should finish within seconds"):
            expect(self.seconds).to(be_below(ROUTING_SECONDS))
