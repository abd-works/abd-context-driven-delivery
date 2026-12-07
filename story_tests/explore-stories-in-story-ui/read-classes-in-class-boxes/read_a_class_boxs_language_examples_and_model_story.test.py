from __future__ import annotations

import json

from expects import equal, expect

from cdd_guidance.practices.ux.model.claude_design.fixtures.linked_terms_project import CART_CARD, LinkedTermsProject
from cdd_guidance.practices.ux.model.claude_design.canvas_graph import facts_on_nodes
from story_test import and_, given, scenario, story, then, when

# Epic: Explore Stories In Story UI
# Sub-epic: Read Classes In Class Boxes
# Map: ../../../.context/story-map.md#e-read-classes-in-class-boxes
# Scenarios: read_classes_in_class_boxes_story.test.md#story-read-a-class-boxs-language-examples-and-model
# Domain tier: the class box is drawn from the explorer's data, its cards and their examples; the box's sections in the
# page, in order, are checked in story_canvas_spec.py and clicked in story_explorer_heavy_spec.py.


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


# Story: Read A Class Box's Language, Examples And Model
# Actor: Person
with story("Read A Class Box's Language, Examples And Model"):  # id:st-2af32g
    with scenario("A class box shows the class's language, its examples and its model in that order"):  # id:sc-pmtmla
        with given("the bookshop's class model writes Cart's definition above a rule and its members below it"):
            self.project = LinkedTermsProject()
        with and_("a step writes the cart examples beside a linked cart, so they demonstrate Cart"):
            self.page = _explorer(self.project)
        with when("the Person opens the term Cart in a step"):
            self.card = _data_of(self.page, "classCards")[CART_CARD]
            self.examples = _data_of(self.page, "classExamples")[CART_CARD]
        with then("Cart's class box shows Language, Examples and Model, in that order"):
            expect([self.card["language"] != "", self.examples != [], self.card["sections"] != []]).to(equal([True, True, True]))
        with and_("Language reads the definition and Model starts at the members below the rule"):
            expect((self.card["language"], self.card["sections"][0]["m"][0]["x"])).to(equal(("A cart holds the lines a Customer picks.", "+ add(line)")))
            self.project.remove()
    with scenario("A class box's model gathers the members under the concept each serves"):  # id:sc-nxj5hi
        with given("the domain model writes Cart's add and lines under the concept Lines"):
            self.project = LinkedTermsProject()
            self.page = _explorer(self.project)
        with when("the Person opens the term Cart in a step"):
            self.card = _data_of(self.page, "classCards")[CART_CARD]
        with then("Cart's Model shows Lines, holding add and lines in the order the model writes them"):
            expect([(section["n"], [member["x"] for member in section["m"]]) for section in self.card["sections"]]).to(equal(
                [("Lines", ["+ add(line)", "+ << composition >> lines: Line[]"])]))
            self.project.remove()
