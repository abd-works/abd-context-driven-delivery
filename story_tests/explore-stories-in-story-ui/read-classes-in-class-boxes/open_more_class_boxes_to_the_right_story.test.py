from __future__ import annotations

import json

from expects import equal, expect

from cdd_guidance.practices.ux.model.claude_design.fixtures.linked_terms_project import CART_CARD, LINE_CARD, LinkedTermsProject
from cdd_guidance.practices.ux.model.claude_design.canvas_graph import facts_on_nodes
from story_test import given, scenario, story, then, when

# Epic: Explore Stories In Story UI
# Sub-epic: Read Classes In Class Boxes
# Map: ../../../.context/story-map.md#e-read-classes-in-class-boxes
# Scenarios: read_classes_in_class_boxes_story.test.md#story-open-more-class-boxes-to-the-right
# Domain tier: a box opens another class from the link a member of its card holds, the class the member's own type edge
# (hasType) names. Opening, keeping and closing the boxes in the
# dock, and the dock scrolling at the explorer's right-hand edge, run in story_explorer_heavy_spec.py and were walked
# on pml-web's Choose Lines.


def _cards_of(project) -> dict:
    """Each class's card, from the graph the canvas carries beside the explorer (project/graph.js), keyed by the class
    node's id, as the explorer page reads them."""
    return facts_on_nodes(project.graph_script(), "card")


# Story: Open More Class Boxes To The Right
# Actor: Person
with story("Open More Class Boxes To The Right"):  # id:st-ahghqt
    with scenario("A class a box names opens its own box"):  # id:sc-5buecp
        with given("Cart's class box names Line in its model"):
            self.project = LinkedTermsProject().relate_members()
            self.cards = _cards_of(self.project)
        with when("the Person opens Line inside Cart's box"):
            links = [link for section in self.cards[CART_CARD]["sections"] for member in section["m"] for link in member.get("l", [])]
            self.opened = dict(links)["Line"]
        with then("Line's class box opens to the right of Cart's, as it would from a step"):
            expect((self.opened, self.cards[self.opened]["title"])).to(equal((LINE_CARD, "Line «Entity»")))
            self.project.remove()
