from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect

from guidance_page_project import STORY_MAP, GuidancePageProject, formats_chosen, write_checkout_flow
from story_test import and_, but_, given, pending, scenario, story, then, when

# Epic: Work In A Session
# The panel's three buttons and the panes drawing each answer is proven in guidance-page.test.tsx; the steps here make the
# calls the page makes. Each scenario was walked by hand on the live page
# (.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/list-session-files/); one the page
# or a browser alone decides is pending here and names the test that proves it.

ORDER = "src/order.py"


def open_at_discovery() -> GuidancePageProject:
    """checkout-flow with Stories and Clean Engineering on and only Discovery chosen: its story map, which Discovery
    writes, and src/order.py, which it does not."""
    page = GuidancePageProject()
    write_checkout_flow(page.repository)
    page.press("practice", "ddd")
    page.press("practice", "clean_engineering")
    page.write(ORDER, "class Order:\n    def count(self) -> int:\n        return 0\n")
    return page


# Story: List Session Files
# Actor: Person
with story("List Session Files"):
    with scenario("Start on Session files in every pane"):
        with given("nobody chose which files checkout-flow's panes show, and only Discovery is chosen"):
            self.page = open_at_discovery()
        with when("the Person opens the guidance page"):
            self.files = self.page.files_listed()
            self.shown = self.page.nodes_drawn()
        with then("the guidance panel shows Session files chosen"):
            expect(self.page.guidance()["files_shown"]).to(equal("session"))
        with and_("the File Explorer lists the story map, which Discovery writes"):
            expect(self.files).to(contain(STORY_MAP))
        with but_("not src/order.py, which it does not"):
            expect(self.files).not_to(contain(ORDER))
        with and_("the Knowledge Graph app does not show the class Order"):
            expect([name for _, name in self.shown]).not_to(contain("Order"))

    with scenario("Show all files in every pane"):
        with given("only Discovery is chosen, so neither pane shows src/order.py"):
            self.page = open_at_discovery()
        with when("the Person presses All files in the guidance panel"):
            self.page.press("files", "all")
            self.files = self.page.files_listed()
            self.shown = self.page.nodes_drawn()
        with then("the File Explorer lists src/order.py and the story map"):
            expect(self.files).to(contain(ORDER, STORY_MAP))
        with and_("the Knowledge Graph app shows the class Order"):
            expect([name for _, name in self.shown]).to(contain("Order"))

    with scenario("Keep the files chosen after a reload"):
        with given("the Person chose All files in the guidance panel"):
            self.page = open_at_discovery()
            self.page.press("files", "all")
        with when("the Person loads the page again"):
            self.guidance = self.page.guidance()
        with then("the guidance panel shows All files chosen"):
            expect(self.guidance["files_shown"]).to(equal("all"))
    with scenario("List all files, then the session's files"):
        pending("The fixture holds no Specification scenarios file: story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list-session-files.story.ui_e2e_spec.py runs it on checkout-flow's scenarios file, as the walk saw it on the live page")
        with given("the guidance panel has Discovery chosen, and the session's root holds *.context/stories-story-map.md* of the story map, *specs/checkout.md* of Specification's scenarios, and *notes/plain.txt* and *src/order.py* of no fidelity"):
            raise NotImplementedError
        with when("the Person presses All files in the guidance panel"):
            raise NotImplementedError
        with then("the File Explorer lists *stories-story-map.md*, *checkout.md*, *plain.txt* and *order.py*"):
            raise NotImplementedError
        with and_("lists *checkout.md* though its stage is not chosen"):
            raise NotImplementedError
        with when("the Person presses Session files"):
            raise NotImplementedError
        with then("the File Explorer lists *stories-story-map.md* alone"):
            raise NotImplementedError
    with scenario("List the files again on each press"):
        pending("The page and the server's listing decide it: panel/apps/guidance_panel/shared/files/files-page.spec.ts 'with a file renamed on disk since the page listed it'; story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list-session-files.story.ui_e2e_spec.py runs it in a browser")
        with given("the File Explorer lists *src/order.py* with All files chosen, and *order.py* was renamed *basket.py* on disk since the page opened"):
            raise NotImplementedError
        with when("the Person presses Session files, then All files again"):
            raise NotImplementedError
        with then("the File Explorer lists *src/basket.py*"):
            raise NotImplementedError
        with and_("lists *src/order.py* no longer as a file to open"):
            raise NotImplementedError
    with scenario("List this session's own files in a folder with no git"):
        pending("Needs a project with no git repository: story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list-session-files.story.ui_e2e_spec.py 'opened on a plain folder, no git repository'")
        with given("the guidance page is opened on a project in a plain folder, with no git repository, whose session's root holds its story map *.context/story-map.md*, the session's sketch *.context/{session}-sketch.md*, and *notes/plain.txt* of no fidelity"):
            raise NotImplementedError
        with when("the Person presses Session files"):
            raise NotImplementedError
        with then("the File Explorer lists *story-map.md*, the file the session's story map fidelity declares, and the session's sketch"):
            raise NotImplementedError
        with and_("leaves out *plain.txt*"):
            raise NotImplementedError
    with scenario("List every file whatever formats are chosen"):
        with given("the guidance panel has Discovery chosen and the code format off"):
            self.page = open_at_discovery()
            self.page.press("format", "markdown")
            expect(formats_chosen(self.page.guidance())).not_to(contain("code"))
        with when("the Person presses All files"):
            self.page.press("files", "all")
            self.files = self.page.files_listed()
        with then("the File Explorer lists every file of the session's folders, its code and pictures too"):
            expect(self.files).to(contain(ORDER, STORY_MAP))
    with scenario("Keep a published design canvas"):
        pending("The page decides it: panel/apps/guidance_panel/shared/files/file-bar.spec.ts 'should keep a published design canvas in This session, which opens at its link'")
        with given("the File Explorer lists a design canvas published at its link, unchanged, and *cart.py*, unchanged"):
            raise NotImplementedError
        with when("the Person presses Changes"):
            raise NotImplementedError
        with then("the File Explorer lists the design canvas alone, which opens at its link"):
            raise NotImplementedError
    with scenario("List the story map files of another project"):
        pending("Needs a second project and the draw.io viewer: story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list-session-files.story.ui_e2e_spec.py 'opened on another project'")
        with given("the guidance page is opened on another project, its link naming design-review's stories-story-map"):
            raise NotImplementedError
        with when("the Person presses Session files"):
            raise NotImplementedError
        with then("the File Explorer lists that project's *story-map.drawio* and *story-map.whiteboard* as the story map files on disk, not a file of the CDD checkout, since a diagram is drawn in draw.io and on a whiteboard"):
            raise NotImplementedError
        with and_("marks the story map files it does not hold, such as *thin-slice.whiteboard*, as not generated yet"):
            raise NotImplementedError
    with scenario("List this session's files of the plain folder the page's link names"):
        pending("Needs a project with no git repository: story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list-session-files.story.ui_e2e_spec.py 'opened on a plain folder, no git repository'")
        with given("the guidance page is opened on a plain folder, its link naming plain-work's stories-story-map"):
            raise NotImplementedError
        with when("the Person presses Session files"):
            raise NotImplementedError
        with then("the File Explorer lists *.context/plain-work-sketch.md* and *.context/story-map.md*"):
            raise NotImplementedError
