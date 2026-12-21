from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect

from guidance_page_project import STORY_MAP, GuidancePageProject, formats_chosen, write_checkout_flow
from story_test import and_, but_, given, scenario, story, then, when

# Epic: Filter All UIs By Format
# The pages drawing a change made elsewhere within a second, with no press there, is proven in guidance-page.test.tsx; the
# steps here make the calls the panel, the File Explorer and the Knowledge Graph app make.

DRAWING = ".context/story-map.drawio"


def open_with_both_formats() -> GuidancePageProject:
    """checkout-flow with Stories on alone and its story map in markdown and in drawio, both formats chosen. The drawing
    holds no cells, since a list names a file by its format alone."""
    page = GuidancePageProject()
    write_checkout_flow(page.repository)
    (page.repository / DRAWING).write_text("<mxfile><diagram><mxGraphModel><root/></mxGraphModel></diagram></mxfile>", encoding="utf-8")
    page.press("practice", "ddd")
    page.press("format", "diagram")
    return page


def files_drawn(page: GuidancePageProject) -> tuple[set[str], list[str]]:
    """What the Knowledge Graph app shows of Stories: the trees the session answers whole (session.graph_trees), kept by
    the page to the filter the session's selection answers, each entry by the files it names (ExplorerEntry.files): the
    files its epics shown were read from, and the files the filter lets a node be read from. The graph reads the story
    map's nodes from its markdown, the drawing being a render of the same map, so only the filter tells a drawing shown
    from one left out."""
    narrowed = page.graph_filter()
    answered = page.ask(page.repository, "session.graph_trees", {"session": "checkout-flow"})
    areas = [entry for tree in answered["trees"] for entry in tree["children"] if entry["node"]["type"] == "Area"]
    written_in = set(narrowed.get("written_in") or [])
    epics = {entry["node"]["source"]["file"] for area in areas for entry in area["children"] if entry["node"]["type"] == "Epic" and (not written_in or written_in & set(entry["files"]))}
    return epics, narrowed["written_in"]


# Story: Show Only Chosen Formats In Every Open UI
# Actor: Person
with story("Show Only Chosen Formats In Every Open UI"):
    with scenario("Show only the files of the format chosen in every open pane"):
        with given("++checkout-flow++'s story map is written in markdown, *.context/story-map.md*, and in drawio, *.context/story-map.drawio*"):
            self.page = open_with_both_formats()
        with and_("the File Explorer and the Knowledge Graph app are open, with the markdown and diagram formats chosen"):
            expect(self.page.files_listed()).to(contain(STORY_MAP, DRAWING))
        with when("the Person turns the diagram format off in the guidance panel"):
            self.page.press("format", "diagram")
            self.drawn = files_drawn(self.page)
        with then("the File Explorer lists *story-map.md*"):
            expect(self.page.files_listed()).to(contain(STORY_MAP))
        with but_("not *story-map.drawio*"):
            expect(self.page.files_listed()).not_to(contain(DRAWING))
        with and_("the Knowledge Graph app holds only the nodes read from *story-map.md*"):
            expect(self.drawn).to(equal(({STORY_MAP}, [STORY_MAP])))

    with scenario("Turn a format back on to show its files again"):
        with given("the File Explorer lists *story-map.md* and not *story-map.drawio*, with only the markdown format chosen"):
            self.page = open_with_both_formats()
            self.page.press("format", "diagram")
            expect(DRAWING in self.page.files_listed()).to(equal(False))
        with when("the Person turns the diagram format on in the guidance panel"):
            self.page.press("format", "diagram")
        with then("the File Explorer lists *story-map.md* and *story-map.drawio*"):
            expect(self.page.files_listed()).to(contain(STORY_MAP, DRAWING))

    with scenario("Show a format turned off on the chat bar in every open pane"):
        with given("the File Explorer lists *story-map.md* and *story-map.drawio*"):
            self.page = open_with_both_formats()
            self.drawn = self.page.guidance()["version"]
        with when("the Person turns the diagram format off on the chat bar"):
            self.page.press("format", "diagram")
        with then("within a second, with no press in the guidance panel or the File Explorer, the guidance panel shows diagram not chosen"):
            heard = self.page.ask(self.page.repository, "session.guidance_selection_after", {"session": "checkout-flow", "version": self.drawn})
            expect(formats_chosen(heard)).to(equal(["markdown"]))
        with and_("the File Explorer no longer lists *story-map.drawio*"):
            expect(self.page.files_listed()).not_to(contain(DRAWING))

    with scenario("Open a pane on the formats already chosen"):
        with given("only the markdown format is chosen for ++checkout-flow++"):
            self.page = open_with_both_formats()
            self.page.press("format", "diagram")
        with but_("the File Explorer pane is off"):
            self.page.ask(self.page.repository, "pane.turn_on", {"pane": "file-explorer", "is_on": False})
        with when("the Person turns the File Explorer pane on"):
            self.page.ask(self.page.repository, "pane.turn_on", {"pane": "file-explorer", "is_on": True})
        with then("the File Explorer lists *story-map.md*"):
            expect(self.page.files_listed()).to(contain(STORY_MAP))
        with but_("not *story-map.drawio*"):
            expect(self.page.files_listed()).not_to(contain(DRAWING))
