"""View File In Source View in a real browser, on the Files app served for real (files_app_browser.FilesStack), and opened
on another project (files_app_browser.FilesStack.on_another_project): its server started for this CDD checkout, and the
page on a throwaway project.

Scenarios: read_files_in_source_view_story.test.md, in read-files-in-source-view."""

import json
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from files_app_browser import (
    CODE_FIDELITIES,
    NBSP,
    README,
    README_TEXT,
    SHOWN_MILLISECONDS,
    TICKET_CODE,
    TICKET_FIRST_LINE,
    FilesStack,
    lines_in_order,
    listed,
    problem_said,
    settled,
)
from space.kanban.graph_view_examples import BOARD_CODE, BOARD_TEXT, CHECKOUT_FLOW
from space.session.files.session_file import VIEWER_SHOWS_LINES


# Seed: a code file one line longer than the viewer shows.
LONG_CODE = str(Path(BOARD_CODE).with_name("big.py").as_posix())


LONG_TEXT = "pass" + chr(10) * VIEWER_SHOWS_LINES + "pass"


# The most a person waits for a file's source once a link opens it, whether or not the session has read its graph,
# which with no saved graph takes minutes on a large repository (ryder-06).
SOURCE_SHOWN_SECONDS = 3


def _opened_on(stack, path: str, asked: list):
    """A page on checkout-flow's files opened on path, as a link naming the file opens it, keeping whether each read of
    the file it posts asks for its folds, in the order posted."""
    page = stack.browser.new_page(viewport={"width": 1600, "height": 900})
    page.on("request", lambda request: asked.append(json.loads(request.post_data or "{}").get("folds")) if request.method == "POST" and request.url.endswith("/file") else None)
    query = urllib.parse.urlencode({"files": CHECKOUT_FLOW.name, "fidelity": CODE_FIDELITIES, "project": str(stack.project), "file": path})
    page.goto(f"http://127.0.0.1:{stack.port}/?{query}")
    return page


with description("Story: View File In Source View") as self:
    with context("with checkout-flow's files, which change on disk while the page lists them"):
        with before.all:
            self.stack = FilesStack()
            (self.stack.project / README).write_text(README_TEXT, encoding="utf-8")

        with after.all:
            self.stack.close()

        with context("Scenario: Say so when a listed file is gone"):
            with before.all:
                self.page = self.stack.open(CHECKOUT_FLOW.name, CODE_FIDELITIES)
                entry = listed(self.page, BOARD_CODE)
                (self.stack.project / BOARD_CODE).unlink()
                entry.click()
                self.said = problem_said(self.page)

            with after.all:
                self.page.close()
                (self.stack.project / BOARD_CODE).write_text(BOARD_TEXT, encoding="utf-8")

            with it("Then the Files app says board.py did not open because nothing is at that path"):
                expect(self.said).to(contain(f"{BOARD_CODE} did not open", f"nothing at {BOARD_CODE}"))

            with it("And shows no editor for it, so nothing can be saved over it"):
                expect(self.page.locator(".view-lines").count()).to(equal(0))

        with context("Scenario: Refuse a file longer than the viewer shows"):
            with before.all:
                (self.stack.project / LONG_CODE).write_text(LONG_TEXT, encoding="utf-8")
                self.page = self.stack.open(CHECKOUT_FLOW.name, CODE_FIDELITIES)
                listed(self.page, LONG_CODE).click()
                self.said = problem_said(self.page)

            with after.all:
                self.page.close()
                (self.stack.project / LONG_CODE).unlink()

            with it("Then the Files app says big.py did not open, naming its lines and the most the viewer shows"):
                expect(self.said).to(contain(f"{LONG_CODE} did not open", f"{VIEWER_SHOWS_LINES + 1:,} lines", f"at most {VIEWER_SHOWS_LINES:,}"))

            with it("And the next file the Person views opens as before"):
                self.page.locator(f'button.file-entry[title="{BOARD_CODE}"]').click()
                self.page.locator(".view-lines .view-line").first.wait_for(timeout=SHOWN_MILLISECONDS)
                expect(self.page.locator(".files-problem").all_inner_texts()).to(equal([]))

        with context("Scenario: Switch a rendered file to its source and back"):
            with before.all:
                self.page = self.stack.viewing(README)
                self.page.get_by_role("button", name="Source", exact=True).click()
                self.page.locator(".view-lines .view-line").first.wait_for(timeout=SHOWN_MILLISECONDS)

            with after.all:
                self.page.close()

            with it("Then the source view shows README.md's text, its first line reading # Checkout, with Wrap lines beside the toggle"):
                first = self.page.locator(".view-lines .view-line").evaluate_all("lines => lines.sort((one, other) => one.offsetTop - other.offsetTop)[0].innerText")
                expect((first.replace(NBSP, " "), self.page.get_by_role("button", name="Wrap lines").count())).to(equal(("# Checkout", 1)))

            with it("And pressing Rendered shows Checkout as a heading again"):
                self.page.get_by_role("button", name="Rendered", exact=True).click()
                heading = self.page.locator(".file-rendered").get_by_role("heading", name="Checkout", level=1)
                heading.wait_for(timeout=SHOWN_MILLISECONDS)
                expect(self.page.locator(".view-lines").count()).to(equal(0))

        with context("Scenario: Show only the source view for a file with no rendered form"):
            with before.all:
                self.page = self.stack.viewing(BOARD_CODE)
                self.page.locator(".view-lines .view-line").first.wait_for(timeout=SHOWN_MILLISECONDS)

            with after.all:
                self.page.close()

            with it("Then the Files app shows board.py in the source view, with no Rendered or Source toggle"):
                expect(self.page.locator(".file-render-toggle").count()).to(equal(0))

    with context("with checkout-flow's files on a session with no saved graph"):
        with context("Scenario: Show the source before its folds"):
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

    with context("opened on another project"):
        with before.all:
            self.stack = FilesStack.on_another_project()

        with after.all:
            self.stack.close()

        with context("Scenario: Show a code file in the viewer with its lines numbered, Example: another project"):
            with before.all:
                self.page = self.stack.open(CHECKOUT_FLOW.name, CODE_FIDELITIES)
                listed(self.page, TICKET_CODE).click()
                self.page.locator(f'section.open-file[aria-label="{TICKET_CODE}"] .view-lines .view-line').first.wait_for(timeout=SHOWN_MILLISECONDS)

            with after.all:
                self.page.close()

            with it("Then the source view shows that project's ticket.py, its first line reading class Ticket:, not the CDD checkout's"):
                expect(lines_in_order(self.page, TICKET_CODE)[0]).to(equal(TICKET_FIRST_LINE))
