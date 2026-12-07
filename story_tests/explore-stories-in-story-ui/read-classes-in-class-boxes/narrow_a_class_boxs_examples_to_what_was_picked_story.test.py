from __future__ import annotations

import json

from expects import equal, expect

from cdd_guidance.practices.ux.model.claude_design.fixtures.linked_terms_project import CART_CARD, OUTLINE, LinkedTermsProject
from cdd_guidance.practices.ux.model.claude_design.canvas_graph import facts_on_nodes
from story_test import given, scenario, story, then, when

# Epic: Explore Stories In Story UI
# Sub-epic: Read Classes In Class Boxes
# Map: ../../../.context/story-map.md#e-read-classes-in-class-boxes
# Scenarios: read_classes_in_class_boxes_story.test.md#story-narrow-a-class-boxs-examples-to-what-was-picked
# Domain tier: the examples each step group names, which the box narrows to what was picked. The picks themselves (a
# story, an outline's example, a step) run in story_explorer_heavy_spec.py.


def _data_of(page: str, method: str):
    """What the explorer page's method returns, as its data holds it: its tree from the page, and each class's card
    (classCards) or examples table (classExamples) from the graph the canvas carries beside it (project/graph.js), keyed
    by the class node's id, as the page reads them."""
    if method in _FROM_GRAPH:
        return facts_on_nodes(page.graph, _FROM_GRAPH[method])
    return json.loads(page.split(method + "() {\nreturn ", 1)[1].split(";\n}", 1)[0])


# The explorer's data it reads from the canvas's graph, by the fact on a class's node.
_FROM_GRAPH = {"classCards": "card", "classExamples": "examples"}


class _Page(str):
    """An explorer page with the graph script the canvas carries beside it."""

    graph = ""


def _explorer(project) -> _Page:
    page = _Page(project.explorer())
    page.graph = project.graph_script()
    return page


def _named(page: str, scenario_at: int, group_at: int) -> list:
    """The names of the cart examples step group group_at of Choose Plan's scenario scenario_at names."""
    group = _data_of(page, "tree")[0]["e"][0]["s"][0]["c"][scenario_at]["t"][group_at]
    rows = _data_of(page, "classExamples")[CART_CARD]
    return [rows[place]["n"] for place in group.get("e", {}).get(CART_CARD, [])]


# Story: Narrow A Class Box's Examples To What Was Picked
# Actor: Person
with story("Narrow A Class Box's Examples To What Was Picked"):  # id:st-rb14se
    with scenario("A step that links a term before an example's name names that example"):
        with given("Choose Plan's steps name the cart example empty cart"):
            self.project = LinkedTermsProject()
            self.page = _explorer(self.project)
        with when("the Person picks the step that links Cart before empty cart and opens the term Cart"):
            self.named = _named(self.page, 0, 1)
        with then("Cart's class box shows empty cart only"):
            expect(self.named).to(equal(["empty cart"]))
            self.project.remove()
    with scenario("An outline's step names the outline's rows"):
        with given("Choose Plan's outline Pick a cart fills its rows' lines in a step that links cart"):
            self.project = LinkedTermsProject()
            self.page = _explorer(self.project)
        with when("the Person opens the term Cart in that step"):
            self.named = _named(self.page, 1, 0)
        with then("Cart's class box can show each of the outline's rows, one at a time as each is picked"):
            expect(self.named).to(equal(["one line", "two lines"]))
            expect({row["t"] for row in _data_of(self.page, "classExamples")[CART_CARD][2:]}).to(equal({OUTLINE}))
            self.project.remove()
    with scenario("A step that names no example shows its story's, saying so"):  # id:sc-6bk3lr
        with given("Choose Plan's first step names no cart example"):
            self.project = LinkedTermsProject()
            self.page = _explorer(self.project)
        with when("the Person opens the term Cart in that step"):
            self.named = _named(self.page, 0, 0)
        with then("the step names none of its own, so Cart's class box shows Choose Plan's"):
            expect(self.named).to(equal([]))
            self.project.remove()
