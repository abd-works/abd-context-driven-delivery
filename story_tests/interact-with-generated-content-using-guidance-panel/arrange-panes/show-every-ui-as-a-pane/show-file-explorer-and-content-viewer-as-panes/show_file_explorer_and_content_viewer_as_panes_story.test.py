from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect

from guidance_page_project import KNOWLEDGE_GRAPH, STORY_MAP, GuidancePageProject, formats_chosen, write_checkout_flow
from story_test import and_, given, scenario, story, then, when

# Epic: Show Every UI As A Pane
# The session decides from the parent whether a format pressed is chosen alone (Session.toggle_guidance), so a press on
# the panel and on the chat bar is the same call with nothing else sent.

FILE_EXPLORER = "file-explorer"
STORY_TEST = "story_tests/sell-books/fill-cart/fill_cart_story.test.py"


def open_with_code() -> GuidancePageProject:
    """A session with Stories on at Discovery and Implementation, whose files are a story map and a story test in code,
    with the markdown format chosen alone."""
    page = GuidancePageProject()
    write_checkout_flow(page.repository)
    page.press("practice", "ddd")
    page.press("stage", "implementation")
    (page.repository / STORY_TEST).parent.mkdir(parents=True)
    (page.repository / STORY_TEST).write_text("# Story: Add Book\n", encoding="utf-8")
    for label in formats_chosen(page.guidance()):
        if label != "markdown":
            page.press("format", label)
    if not formats_chosen(page.guidance()):
        page.press("format", "markdown")
    return page


def choose_code(page: GuidancePageProject) -> None:
    """The press on the code chip, in the panel or on the chat bar: the session chooses it alone while a pane other than
    the File Explorer is the parent."""
    page.press("format", "code")


# Story: Show File Explorer And Content Viewer As Panes
# Actor: Person
with story("Show File Explorer And Content Viewer As Panes"):
    with scenario("Choose several formats while the File Explorer is the parent"):
        with given("the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd"):
            self.page = open_with_code()
        with and_("that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with the markdown [format group](../../../../space/guidance_panel/.context/guidance-panel-model.md#formatgroupview) chosen"):
            expect(formats_chosen(self.page.guidance())).to(equal(["markdown"]))
        with and_("the File Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) is on, and is the parent"):
            self.page.ask(self.page.repository, "pane.make_parent", {"pane": FILE_EXPLORER, "is_parent": True})
        with when("the Person chooses the code [format group](../../../../space/guidance_panel/.context/guidance-panel-model.md#formatgroupview) in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)"):
            choose_code(self.page)
        with then("the panel shows markdown and code both chosen"):
            expect(sorted(formats_chosen(self.page.guidance()))).to(equal(["code", "markdown"]))
        with and_("the File Explorer lists the session's markdown files and its code files"):
            expect(self.page.files_listed()).to(contain(STORY_MAP, STORY_TEST))

    with scenario("Choose one format at a time while another pane is the parent"):
        with given("the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd"):
            self.page = open_with_code()
        with and_("that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with the markdown [format group](../../../../space/guidance_panel/.context/guidance-panel-model.md#formatgroupview) chosen"):
            expect(formats_chosen(self.page.guidance())).to(equal(["markdown"]))
        with and_("the File Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) is on"):
            self.page.ask(self.page.repository, "pane.turn_on", {"pane": "file-explorer", "is_on": True})
        with and_("the Knowledge Graph app is on, and is the parent"):
            self.page.ask(self.page.repository, "pane.make_parent", {"pane": KNOWLEDGE_GRAPH, "is_parent": True})
        with when("the Person chooses the code [format group](../../../../space/guidance_panel/.context/guidance-panel-model.md#formatgroupview) in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)"):
            choose_code(self.page)
        with then("the panel shows code chosen and markdown no longer chosen"):
            expect(formats_chosen(self.page.guidance())).to(equal(["code"]))
        with and_("the File Explorer lists the session's code files only"):
            listed = self.page.files_listed()
            expect((STORY_TEST in listed, STORY_MAP in listed)).to(equal((True, False)))

    with scenario("Choose one format at a time on the chat bar while another pane is the parent"):
        with given("the session graph-fixes is open on the chat bar, with the markdown format group chosen"):
            self.page = open_with_code()
            expect(formats_chosen(self.page.guidance())).to(equal(["markdown"]))
        with when("the Person chooses the code format group on the chat bar while the Knowledge Graph app is the parent"):
            self.page.ask(self.page.repository, "pane.make_parent", {"pane": KNOWLEDGE_GRAPH, "is_parent": True})
            choose_code(self.page)
        with then("the chat bar and the panel show code chosen and markdown no longer chosen"):
            expect(formats_chosen(self.page.guidance())).to(equal(["code"]))
