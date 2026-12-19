from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect

from guidance_page_project import KNOWLEDGE_GRAPH, STORY_MAP, GuidancePageProject, formats_chosen, write_checkout_flow
from story_test import and_, but_, given, scenario, story, then, when

# Epic: Show Every UI As A Pane
# The page decides what the File Explorer and the Content Viewer show, so each scenario of theirs is pending here and
# names the page's test that proves it; each was walked by hand on the live page
# (.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/show-file-explorer-and-content-viewer-as-panes/).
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

    with scenario("Show the file list and the open files as two panes"):
        pending("The page decides it: panel/apps/guidance_panel/shared/files/files-page.spec.ts and panel/apps/content_viewer/chosen-nodes.test.tsx 'The Content Viewer'")
        with given("the guidance panel is open on the repo abd-cdd"):
            raise NotImplementedError
        with and_("that repo's session graph-fixes is open, with Stories and Clean Engineering on"):
            raise NotImplementedError
        with and_("the File Explorer pane is on"):
            raise NotImplementedError
        with and_("the Content Viewer is on, beside it"):
            raise NotImplementedError
        with when("the Person opens the guidance page"):
            raise NotImplementedError
        with then("the File Explorer shows the session's files and the Knowledge Graph app, and opens no file itself"):
            raise NotImplementedError
        with and_("the Content Viewer shows only the open files, or the nodes chosen, beside it"):
            raise NotImplementedError
        with and_("the File Explorer keeps its title, its list, folder and graph views, the violations panel while rules are counted and the format alignment while a format is behind, in the guidance page's look"):
            raise NotImplementedError
        with but_("neither pane draws stage, practice or format toggles, a files shown or Rules toggle, a Send fixes directly switch, a failure band or a sync bar of its own, each pane's sync toggle sitting in its title"):
            raise NotImplementedError

    with scenario("Show the node chosen in the Knowledge Graph app"):
        pending("The page decides it: panel/apps/content_viewer/chosen-nodes.test.tsx 'A node chosen in a markdown file' and panel/apps/guidance_panel/shared/files/files-graph.spec.ts 'should mark it chosen in every tree'")
        with given("the guidance page shows the Knowledge Graph app and the Content Viewer, each a pane"):
            raise NotImplementedError
        with and_("*add_book_to_cart_story.test.md* holds the scenario *Add a book in stock* on its lines 42 to 53"):
            raise NotImplementedError
        with and_("the Knowledge Graph app is the parent, which the Content Viewer follows"):
            raise NotImplementedError
        with when("the Person presses the scenario *Add a book in stock* in the Knowledge Graph app's tree"):
            raise NotImplementedError
        with then("the Content Viewer shows that scenario alone: the name of its file, then lines 42 to 53 rendered as a page, with Source a press away"):
            raise NotImplementedError
        with and_("it shows the rules that scenario runs above its lines, each coloured by what it found"):
            raise NotImplementedError
        with but_("the Knowledge Graph app draws no source of its own"):
            raise NotImplementedError

    with scenario("Show everything below a chosen epic or story"):
        pending("The page decides it: panel/apps/content_viewer/chosen-nodes.test.tsx 'A node of the story map, whose heading alone the graph names'")
        with given("the guidance page shows the Knowledge Graph app and the Content Viewer, each a pane"):
            raise NotImplementedError
        with and_("the graph names an epic and a story of *story-map.md* by the line of its heading"):
            raise NotImplementedError
        with and_("the Knowledge Graph app is the parent, which the Content Viewer follows"):
            raise NotImplementedError
        with when("the Person presses the epic *Fill Cart* in the Knowledge Graph app"):
            raise NotImplementedError
        with then("the Content Viewer shows the story map from that epic's heading up to the next epic, rendered"):
            raise NotImplementedError
        with and_("each story with a link in it carries the callout it has in the whole file"):
            raise NotImplementedError
        with but_("a story shows only its own line and the text under it"):
            raise NotImplementedError

    with scenario("Open a callout on a chosen node's line"):
        pending("The page decides it: panel/apps/content_viewer/chosen-nodes.test.tsx 'should carry the callout its line carries in the whole file, which opens in place'")
        with given("line 31 of *story-map.md*, the story *Add Book To Cart*, links to *add_book_to_cart_story.test.md*"):
            raise NotImplementedError
        with when("the Person presses the story *Add Book To Cart* in the Knowledge Graph app's tree"):
            raise NotImplementedError
        with then("the Content Viewer shows line 31 rendered, with the callout that line has in the whole file"):
            raise NotImplementedError
        with when("the Person presses that callout"):
            raise NotImplementedError
        with then("the section it names opens in place under the line"):
            raise NotImplementedError

    with scenario("Mark the lines a broken rule names on a chosen node"):
        pending("The page decides it: panel/apps/content_viewer/chosen-nodes.test.tsx 'should switch to Source when a rule is pressed, which marks the lines it names there'")
        with given("the Content Viewer shows the scenario *Add a book in stock* rendered, which breaks a rule"):
            raise NotImplementedError
        with when("the Person presses that rule above its lines"):
            raise NotImplementedError
        with then("the Content Viewer shows the scenario's lines as source, under the numbers the file gives them, with the lines the rule names marked and Fix this one offered"):
            raise NotImplementedError

    with scenario("Show part of a file that renders only whole"):
        pending("The page decides it: panel/apps/content_viewer/chosen-nodes.test.tsx 'A node chosen in a JSON file'")
        with given("a chosen node covers some lines of a JSON or HTML file, which are no document of their own"):
            raise NotImplementedError
        with when("the Content Viewer shows it"):
            raise NotImplementedError
        with then("it shows those lines in the source view, with no Rendered toggle"):
            raise NotImplementedError

    with scenario("Show several chosen nodes, each as a part of its own"):
        pending("The page decides it: panel/apps/guidance_panel/shared/files/files-graph.spec.ts 'should show the lines of two nodes of one file, each as a part of its own'")
        with given("the Content Viewer shows the scenario *Add a book in stock*, chosen in the Knowledge Graph app"):
            raise NotImplementedError
        with when("the Person presses the scenario *Cart total follows the quantity* of *change_cart_line_quantity_story.test.md* with Ctrl held"):
            raise NotImplementedError
        with then("the Content Viewer shows both scenarios, *Add a book in stock* first, each with its own file's name, its rules and its lines"):
            raise NotImplementedError
        with when("the Person presses *Add a book in stock* without Ctrl"):
            raise NotImplementedError
        with then("the Content Viewer shows *Add a book in stock* alone"):
            raise NotImplementedError

    with scenario("Show the node chosen in the File Explorer's graph list"):
        pending("The page decides it: panel/apps/guidance_panel/shared/files/files-graph.spec.ts 'with Ticket.activate shown, chosen in the graph list'")
        with given("the File Explorer pane is the Parent and lists the session's graph, and the Content Viewer is on beside it"):
            raise NotImplementedError
        with when("the Person presses the scenario *Add a book in stock* there"):
            raise NotImplementedError
        with then("the Content Viewer shows it as it shows the same scenario pressed in the Knowledge Graph app"):
            raise NotImplementedError
        with and_("both trees mark it as the one chosen"):
            raise NotImplementedError

    with scenario("Open the whole file of a node"):
        pending("The page decides it: panel/apps/content_viewer/chosen-nodes.test.tsx 'should open its whole file rendered, at its first line' and panel/apps/guidance_panel/shared/files/files-graph.spec.ts 'should open the whole of ticket.py'")
        with given("the Content Viewer shows the scenario *Add a book in stock*, lines 42 to 53 of *add_book_to_cart_story.test.md*"):
            raise NotImplementedError
        with when("the Person presses Whole file beside that file's name"):
            raise NotImplementedError
        with then("the Content Viewer shows the whole of *add_book_to_cart_story.test.md* rendered, with that scenario at the top"):
            raise NotImplementedError

    with scenario("Choose a file after a node"):
        pending("The page decides it: panel/apps/guidance_panel/shared/files/files-graph.spec.ts 'should show the whole of story-map.md, and mark no node'")
        with given("the Content Viewer shows the scenario *Add a book in stock*"):
            raise NotImplementedError
        with when("the Person presses *story-map.md* in the File Explorer's list"):
            raise NotImplementedError
        with then("the Content Viewer shows the whole of *story-map.md*"):
            raise NotImplementedError
        with but_("no longer the scenario, and neither tree marks a node as chosen"):
            raise NotImplementedError

    with scenario("Turn the Content Viewer on for a chosen node"):
        pending("The page decides it: panel/apps/guidance_panel/shared/files/files-graph.spec.ts 'should turn the Content Viewer on for it'")
        with given("the guidance panel has the Knowledge Graph app on and the Content Viewer off"):
            raise NotImplementedError
        with and_("the Knowledge Graph app is the parent, which the Content Viewer follows"):
            raise NotImplementedError
        with when("the Person presses the scenario *Add a book in stock* in the Knowledge Graph app's tree"):
            raise NotImplementedError
        with then("the Content Viewer turns on and shows that scenario"):
            raise NotImplementedError
