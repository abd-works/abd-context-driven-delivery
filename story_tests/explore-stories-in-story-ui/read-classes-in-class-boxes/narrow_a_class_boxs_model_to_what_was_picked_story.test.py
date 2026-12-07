from __future__ import annotations

import json
import re

from expects import equal, expect

from cdd_guidance.practices.ux.model.claude_design.fixtures.linked_terms_project import CART_CARD, LINE_CARD, LinkedTermsProject
from cdd_guidance.practices.ux.model.claude_design.canvas_graph import facts_on_nodes
from story_test import given, scenario, story, then, when

# Epic: Explore Stories In Story UI
# Sub-epic: Read Classes In Class Boxes
# Map: ../../../.context/story-map.md#e-read-classes-in-class-boxes
# Scenarios: read_classes_in_class_boxes_story.test.md#story-narrow-a-class-boxs-model-to-what-was-picked
# Domain tier: the words and realization each step group carries, and the members of Cart's model, which the filter
# matches. The filter itself, on and off, runs in story_explorer_heavy_spec.py.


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


def _used_members(page: str, group_at: int, card: str = CART_CARD) -> list:
    """The members of card's model that step group group_at of Choose Plan's first scenario names in its words or its
    realization, as the filter finds them: each member by its name, after its visibility mark and any stereotype."""
    group = _data_of(page, "tree")[0]["e"][0]["s"][0]["c"][0]["t"][group_at]
    said = set(re.split(r"[^a-z0-9_]+", (group["x"] + "\n" + group.get("z", "")).lower()))
    members = [member["x"] for section in _data_of(page, "classCards")[card]["sections"] for member in section["m"]]
    return [member for member in members if re.match(r"^\s*[+\-#~]?\s*(?:(?:«[^»]*»|<<[^>]*>>)\s*)*([A-Za-z_]\w*)", member).group(1).lower() in said]


# Story: Narrow A Class Box's Model To What Was Picked
# Actor: Person
with story("Narrow A Class Box's Model To What Was Picked"):  # id:st-5l5vku
    with scenario("With the filter on, a class box shows only the members the picked step uses"):  # id:sc-eg5902
        with given("Choose Plan's first step group is realized as Catalog.open, Plan.list and Cart.add"):
            self.project = LinkedTermsProject()
            self.page = _explorer(self.project)
        with when("the Person picks that step, opens the term Cart and switches the filter to in scope only"):
            self.used = _used_members(self.page, 0)
        with then("Cart's class box shows only its member add"):
            expect(self.used).to(equal(["+ add(line)"]))
            self.project.remove()
    with scenario("With the filter on, a step that uses none of a class's members says so"):  # id:sc-xvzsna
        with given("Choose Plan's Then steps name the line but call none of its members"):
            self.project = LinkedTermsProject()
            self.page = _explorer(self.project)
        with when("the Person picks those steps with the filter on"):
            self.used = _used_members(self.page, 1, LINE_CARD)
        with then("Line's class box shows no member, saying no member of Line is used in this step"):
            expect(self.used).to(equal([]))
            self.project.remove()
    with scenario("With the filter off, a class box shows every member"):  # id:sc-ghtn10
        with given("the filter was switched to in scope only"):
            self.project = LinkedTermsProject()
            self.page = _explorer(self.project)
        with when("the Person switches it off again"):
            self.members = [member["x"] for section in _data_of(self.page, "classCards")[CART_CARD]["sections"] for member in section["m"]]
        with then("Cart's class box shows every member of its model"):
            expect(self.members).to(equal(["+ add(line)", "+ << composition >> lines: Line[]"]))
            self.project.remove()
