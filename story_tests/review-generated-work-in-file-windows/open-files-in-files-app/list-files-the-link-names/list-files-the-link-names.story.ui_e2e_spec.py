"""List Files The Link Names in a real browser, on the Files app served for real (files_app_browser.FilesStack).

Scenarios: open_files_in_files_app_story.test.md, in open-files-in-files-app."""

import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from files_app_browser import CODE_FIDELITIES, SHOWN_MILLISECONDS, FilesStack, open_files, problem_said, settled
from space.kanban.graph_view_examples import CHECKOUT_FLOW


with description("Story: List Files The Link Names") as self:
    with before.all:
        self.stack = FilesStack()

    with after.all:
        self.stack.close()

    with context("Scenario: Open on no file when the link names none"):
        with before.all:
            self.page = self.stack.open(CHECKOUT_FLOW.name, CODE_FIDELITIES)
            self.page.locator("ul.file-tree li[role=treeitem]").first.wait_for(timeout=SHOWN_MILLISECONDS)
            self.opened = settled(lambda: open_files(self.page), lambda opened: bool(opened))

        with after.all:
            self.page.close()

        with it("Then no file opens in the file view"):
            expect(self.opened).to(equal([]))

        with it("And the file view says Choose a file."):
            expect(self.page.locator(".files-note", has_text="Choose a file.").count()).to(equal(1))

    with context("Scenario: Say so when the project folder the link names is not there"):
        with before.all:
            self.removed = self.stack.top / "removed-worktree"
            self.page = self.stack.browser.new_page()
            query = urllib.parse.urlencode({"files": CHECKOUT_FLOW.name, "fidelity": CODE_FIDELITIES, "project": str(self.removed)})
            self.page.goto(f"http://127.0.0.1:{self.stack.port}/?{query}")
            self.said = problem_said(self.page)

        with after.all:
            self.page.close()

        with it("Then it says the files did not list because that project folder is not there, naming the folder"):
            expect(self.said).to(contain("The files did not list", f"The project folder {self.removed} is not there"))

        with it("But the page holds no word of Python or of the cdd server"):
            expect([word for word in ("python", "cdd server") if word in self.said.lower()]).to(equal([]))
