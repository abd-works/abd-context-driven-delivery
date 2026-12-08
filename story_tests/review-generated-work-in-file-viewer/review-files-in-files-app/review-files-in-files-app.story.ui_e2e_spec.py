"""Review Files In Files App in a real browser, on the Files app served for real and opened on another project
(files_app_browser.FilesStack.on_another_project): its server started for this CDD checkout, the draw.io viewer already
running from a folder of its own, and the page on a throwaway project; and opened on a plain folder, no git repository
(files_app_browser.FilesStack.in_a_plain_folder).

Scenarios: review_files_in_files_app_story.test.md, each example named another project or a plain folder. The Python tiers replay the
rest from review-files-in-files-app.story.shared.py, and the page's own specs hold what only the page shows."""

import json
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it

from files_app_browser import (
    DESIGN_REVIEW,
    DIAGRAM,
    DIAGRAM_CELL,
    DIAGRAM_PAGE,
    DRAWIO_LOADS_MILLISECONDS,
    SHOWN_MILLISECONDS,
    TICKET_CODE,
    WHITEBOARD,
    PLAIN_MAP,
    PLAIN_SKETCH,
    PLAIN_WORK,
    FilesStack,
    all_session_files,
    drawio_editor,
    folders_opened_to,
    lines_in_order,
    settled,
)
from space.kanban.graph_view_examples import BOARD_CODE, CHECKOUT_FLOW

STORY_MAP_FIDELITIES = "stories-story-map"
CODE_FIDELITIES = "stories-acceptance-tests,clean-engineering-code"
# Interaction: the first line of the project's ticket.py; the CDD checkout's own space/kanban/ticket.py opens with its
# docstring.
TICKET_FIRST_LINE = "class Ticket:"
# The most a person waits for a file's source once a link opens it, whether or not the session has read its graph,
# which with no saved graph takes minutes on a large repository (ryder-06).
SOURCE_SHOWN_SECONDS = 3


def listed(page, path: str):
    """The entry of path, once every file under the session's root is listed."""
    all_session_files(page)
    folders_opened_to(page, path)
    entry = page.locator(f'button.file-entry[title="{path}"]')
    entry.wait_for(timeout=SHOWN_MILLISECONDS)
    return entry


with description("Review Files In Files App") as self:
    with context("opened on another project"):
        with before.all:
            self.stack = FilesStack.on_another_project()

        with after.all:
            self.stack.close()

        with context("Story: List This Session Or All Session Files, Scenario: List all session files, then this session's, Example: another project"):
            with before.all:
                self.page = self.stack.open(DESIGN_REVIEW, STORY_MAP_FIDELITIES)
                listed(self.page, DIAGRAM)

            with after.all:
                self.page.close()

            with it("Then the file bar lists that project's story-map.drawio and story-map.whiteboard as the story map files on disk, not a file of the CDD checkout"):
                # The page lists the files again as the session's guidance selection arrives, drawing no entry meanwhile.
                shown = settled(lambda: self.page.locator("button.file-entry:not(.is-missing)").evaluate_all("entries => entries.map(entry => entry.title)"), bool)
                expect(shown).to(equal([DIAGRAM, f"{WHITEBOARD}: opens its board in Claude"]))

            with it("And marks the story map files it does not hold, such as thin-slice.whiteboard, as not generated yet"):
                missing = self.page.locator('button.file-entry.is-missing[title="design/.context/thin-slice.whiteboard: not generated yet"]')
                expect(settled(missing.count, bool)).to(equal(1))

        with context("Story: Open Diagram In Files App, Scenario: Open a diagram beside the file list, Example: another project"):
            with before.all:
                self.page = self.stack.open(DESIGN_REVIEW, STORY_MAP_FIDELITIES)
                listed(self.page, DIAGRAM).click()
                self.editor = drawio_editor(self.page)
                self.editor.locator(".gePageTab.geActivePage").wait_for(timeout=DRAWIO_LOADS_MILLISECONDS)

            with after.all:
                self.page.close()

            with it("Then the draw.io editor shows the cell Place Order, from the project the Files app is opened on"):
                expect(self.editor.get_by_text(DIAGRAM_CELL, exact=True).count()).to(equal(1))

            with it("And its page is named Checkout Story Map, not a blank Page-1"):
                expect(self.editor.locator(".gePageTab.geActivePage").inner_text().strip()).to(equal(DIAGRAM_PAGE))

        with context("Story: View File In Source View, Scenario: Show a code file in the viewer with its lines numbered, Example: another project"):
            with before.all:
                self.page = self.stack.open(CHECKOUT_FLOW.name, CODE_FIDELITIES)
                listed(self.page, TICKET_CODE).click()
                self.page.locator(f'section.open-file[aria-label="{TICKET_CODE}"] .view-lines .view-line').first.wait_for(timeout=SHOWN_MILLISECONDS)

            with after.all:
                self.page.close()

            with it("Then the source view shows that project's ticket.py, its first line reading class Ticket:, not the CDD checkout's"):
                expect(lines_in_order(self.page, TICKET_CODE)[0]).to(equal(TICKET_FIRST_LINE))

    with context("opened on a plain folder, no git repository"):
        with before.all:
            self.stack = FilesStack.in_a_plain_folder()

        with after.all:
            self.stack.close()

        with context("Story: List This Session Or All Session Files, Scenario: List this session's own files in a folder with no git, Example: a plain folder"):
            with before.all:
                self.page = self.stack.open(PLAIN_WORK, STORY_MAP_FIDELITIES)
                self.page.get_by_role("button", name="This session", exact=True).click()
                folders_opened_to(self.page, PLAIN_SKETCH)
                self.page.locator(f'button.file-entry[title="{PLAIN_SKETCH}"]').wait_for(timeout=SHOWN_MILLISECONDS)

            with after.all:
                self.page.close()

            with it("Then the file bar lists .context/plain-work-sketch.md and .context/story-map.md"):
                expect(sorted(self.page.locator("button.file-entry").evaluate_all("entries => entries.map(entry => entry.title)"))).to(equal([PLAIN_SKETCH, PLAIN_MAP]))


def _opened_on(stack, path: str, asked: list):
    """A page on checkout-flow's files opened on path, as a link naming the file opens it, keeping whether each read of
    the file it posts asks for its folds, in the order posted."""
    page = stack.browser.new_page(viewport={"width": 1600, "height": 900})
    page.on("request", lambda request: asked.append(json.loads(request.post_data or "{}").get("folds")) if request.method == "POST" and request.url.endswith("/file") else None)
    query = urllib.parse.urlencode({"files": CHECKOUT_FLOW.name, "fidelity": CODE_FIDELITIES, "project": str(stack.project), "file": path})
    page.goto(f"http://127.0.0.1:{stack.port}/?{query}")
    return page


with description("Story: View File In Source View, Scenario: Show the source before its folds") as self:
    with before.all:
        self.stack = FilesStack()
        self.asked: list = []
        self.had_saved_graph = (self.stack.project / ".sessions" / CHECKOUT_FLOW.name / "graph.json").is_file()
        started = time.monotonic()
        self.page = _opened_on(self.stack, BOARD_CODE, self.asked)
        self.page.locator(".view-lines .view-line").first.wait_for(timeout=SHOWN_MILLISECONDS)
        self.seconds = time.monotonic() - started
        settled(lambda: list(self.asked), lambda asked: len(asked) >= 2)
        self.reading = settled(lambda: self.page.locator(".reading-folds").count(), lambda count: count == 0)

    with after.all:
        self.page.close()
        self.stack.close()

    with it("Then the source view shows board.py within 3 seconds, on a session with no saved graph"):
        expect((self.had_saved_graph, self.seconds < SOURCE_SHOWN_SECONDS)).to(equal((False, True)))

    with it("And its source is asked for before its folds"):
        expect(self.asked[:2]).to(equal([False, True]))

    with it("And it stops saying it is reading the folds once they arrive"):
        expect(self.reading).to(equal(0))
