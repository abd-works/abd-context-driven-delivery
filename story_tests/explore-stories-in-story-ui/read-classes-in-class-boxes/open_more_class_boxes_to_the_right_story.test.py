from __future__ import annotations

import json

from expects import equal, expect

from cdd_guidance.practices.ux.model.claude_design.fixtures.linked_terms_project import CART_CARD, LINE_CARD, LinkedTermsProject
from story_test import given, scenario, story, then, when

# Epic: Explore Stories In Story UI
# Sub-epic: Read Classes In Class Boxes
# Map: ../../../.context/story-map.md#e-read-classes-in-class-boxes
# Scenarios: read_classes_in_class_boxes_story.test.md#story-open-more-class-boxes-to-the-right
# Domain tier: a box opens another class from the links its card holds. Opening, keeping and closing the boxes in the
# dock, and the dock scrolling at the explorer's right-hand edge, run in story_explorer_heavy_spec.py and were walked
# on pml-web's Choose Lines.


def _cards_of(page: str) -> dict:
    return json.loads(page.split("classCards() {\nreturn ", 1)[1].split(";\n}", 1)[0])


# Story: Open More Class Boxes To The Right
# Actor: Person
with story("Open More Class Boxes To The Right"):
    with scenario("A class a box names opens its own box"):
        with given("Cart's class box names Line in its model"):
            self.project = LinkedTermsProject()
            self.cards = _cards_of(self.project.explorer())
        with when("the Person opens Line inside Cart's box"):
            self.opened = self.cards[CART_CARD]["links"]["line"]
        with then("Line's class box opens to the right of Cart's, as it would from a step"):
            expect((self.opened, self.cards[self.opened]["title"])).to(equal((LINE_CARD, "Line «Entity»")))
            self.project.remove()
