"""Send Comments To Chat As Draft, and Send fixes directly, in a real browser on the Files app served for real
(files_app_browser.FilesStack, files_app_comments): a comment on text selected in the rendered view is sent to the chat
that opened the page (file-comments.send), which a chat checking in with the cdd server takes from its mailbox: as a fill,
for the person to edit in its prompt, until Send fixes directly is turned on in the page's head
(board.set_sends_fixes_directly), then as a command.

Scenarios: comment_on_any_window_story.test.md, in interact-with-knowledge-graph-using-ui-components/comment-on-any-window."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it

from files_app_browser import SHOWN_MILLISECONDS, FilesStack
from files_app_comments import ARCHIVE, SELECTED_TO, checked_in, commented, opened_by_lens_chat, taken_with

# Interaction: the comments sent to the chat, one while Send fixes directly is off and one once it is on.
TO_EDIT = "rename to Remove Ticket"
TO_RUN = "drop Archive here"


with description("Story: Send Comments To Chat As Draft") as self:
    with before.all:
        self.stack = FilesStack()
        checked_in(self.stack)

    with after.all:
        self.stack.close()

    with context("Scenario: Send a comment straight to the chat while fixes send directly"):
        with before.all:
            self.page = opened_by_lens_chat(self.stack)
            checked_in(self.stack)
            commented(self.page, SELECTED_TO, SELECTED_TO, TO_EDIT, "Add and send")
            self.while_off = taken_with(checked_in(self.stack), TO_EDIT)
            switch = self.page.get_by_role("switch")
            switch.click()
            self.page.wait_for_function("() => document.querySelector('.sends-directly input').checked", timeout=SHOWN_MILLISECONDS)
            self.kept = json.loads((self.stack.project / ".sessions" / "_board.json").read_text(encoding="utf-8"))
            commented(self.page, ARCHIVE, ARCHIVE, TO_RUN, "Add and send")
            self.while_on = taken_with(checked_in(self.stack), TO_RUN)
            switch.click()
            self.page.wait_for_function("() => !document.querySelector('.sends-directly input').checked", timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then, while Send fixes directly is off, the comment waits in lens-chat's prompt as a fill, for the Person to edit"):
            expect(self.while_off).to(equal(["fill"]))

        with it("And turning Send fixes directly on keeps it for the repository, the switch the CDD Kanban shows too"):
            expect(self.kept).to(equal({"sends_fixes_directly": True}))

        with it("And the next comment is sent to lens-chat as a command, to run without editing"):
            expect(self.while_on).to(equal(["command"]))
