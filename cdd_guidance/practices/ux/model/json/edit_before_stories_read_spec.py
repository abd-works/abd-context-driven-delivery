"""An edit of a UX map made first, while the graph, opened by names, has read the story map and none of the scenarios
files the map links into (card 300fb6bcbc31)."""

import difflib
import json

from expects import be_empty, equal, expect
from mamba import before, context, description, it

import cdd_guidance.practices.ux.model.json.every_node_tool_fixture as shop
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import ShopProject


def _changed_lines(was: str, now: str) -> list[str]:
    return [line.strip() for line in difflib.unified_diff(was.splitlines(), now.splitlines(), n=0, lineterm="") if line[0] in "+-" and line[:3] not in ("+++", "---")]


with description("a UX map whose stories' scenarios files are not read yet") as self:
    with context("kept as the knowledge graph's slice, with a transition edited, which links to no story"):
        with before.all:
            written = UxGraphSlice(shop.graph_read_from(shop.FILES)).text_of(shop.MAP_FILE)
            project = ShopProject(ux_map=written, beside={})
            self.refused = project.call_from_chat("transition.edit_field", {**shop.at(shop.REFRESH), "field": "trigger", "text": "reload"})
            self.changed = _changed_lines(written, project.map_text)

        with it("should make the edit"):
            expect((self.refused, self.changed)).to(equal(("", ['-            "trigger": "refresh",', '+            "trigger": "reload",'])))

        with it("should call no interaction's pair broken, though nobody has read its steps"):
            expect([line for line in self.changed if "step_pair_broken" in line]).to(be_empty)

    with context("with a screen given an interaction that carries out a When and its Then"):
        with before.all:
            project = ShopProject(beside={})
            self.refused = project.call_from_chat("screen.new_interaction", {**shop.at(shop.DETAILS), "name": "the Customer picks a book", "when": shop.PICKS, "thens": [shop.SHOWN]})
            self.map_text = project.map_text

        with it("should find both steps and write the pair"):
            expect(self.refused).to(equal(""))
            details = next(screen for screen in json.loads(self.map_text)["screens"] if screen["name"] == "Book Details")
            expect([each["pair"] for each in details["interactions"]]).to(equal([{"when": shop.PICKS, "thens": [shop.SHOWN]}]))

    with context("with a screen linked to a scenario of one of them"):
        with before.all:
            linked = {**shop.at(shop.DETAILS), "relation": "shows_scenarios", "target": f"{shop.BROWSE}/sort-the-books"}
            self.refused = ShopProject(beside={}).call_from_chat("screen.link", linked)

        with it("should find the scenario"):
            expect(self.refused).to(equal(""))


with description("a button of a UX map kept as the knowledge graph's slice, on a screen that shows a story, the button showing none") as self:
    with before.all:
        written = UxGraphSlice(shop.graph_read_from(shop.FILES)).text_of(shop.MAP_FILE)
        graph = shop.graph_read_from({**shop.FILES, shop.MAP_FILE: written})
        sort = graph.practices.named("ux").reading.in_graph.node_at_path(f"{shop.BOOKS}/sort")
        self.shown = [edge.child.name for kind in ("shows", "shows_scenarios") for edge in graph.edges.from_parent(kind, sort)]

    with it("should still show none once the slice is read"):
        expect(self.shown).to(be_empty)
