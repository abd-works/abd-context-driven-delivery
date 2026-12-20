"""Add Comment To Node Or Edge In Any Window, on text selected in the Files app's rendered view, in a real browser on the
Files app served for real (files_app_browser.FilesStack, files_app_comments): the selection is kept by the real cdd
server as a comment of the chat that opened the page, on the lines it was drawn from (comments.add) and marked on the page, then opened from
its marker and deleted from its card, as the walk of 2026-12-19 did on this repository's README.

Scenarios: comment_on_any_window_story.test.md, in the comment-on-any-window folder above."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it

from files_app_browser import SHOWN_MILLISECONDS, FilesStack
from files_app_comments import SELECTED_ANCHOR, SELECTED_FROM, SELECTED_TO, checked_in, commented, held_comments, opened_by_lens_chat

# Interaction: the words a person comments with, on the text they selected from Handle Ticket Deletion to Delete Ticket.
PERSON_GOALS = "name these as person goals"


with description("Story: Add Comment To Node Or Edge In Any Window") as self:
    with before.all:
        self.stack = FilesStack()
        checked_in(self.stack)

    with after.all:
        self.stack.close()

    with context("Scenario: Comment on text selected in the rendered view"):
        with before.all:
            self.page = opened_by_lens_chat(self.stack)
            commented(self.page, SELECTED_FROM, SELECTED_TO, PERSON_GOALS, "Add")
            self.marker = self.page.locator(".rendered-comment-marker").first
            self.marker.wait_for(timeout=SHOWN_MILLISECONDS)
            self.held = [(comment["start_line"], comment["end_line"], comment["text"]) for comment in held_comments(self.stack)]
            self.marked_line = self.marker.evaluate("marker => marker.parentElement.textContent")
            self.marker.click()
            self.card = self.page.get_by_role("group", name=f"Comment on {SELECTED_ANCHOR}")
            self.card.wait_for(timeout=SHOWN_MILLISECONDS)
            self.card_words = self.card.get_by_label("Comment").input_value()
            # As the walk of 2026-12-19 did: the comment is deleted from the card its rendered marker opened.
            self.card.get_by_role("button", name="Delete", exact=True).click()
            self.card.wait_for(state="detached", timeout=SHOWN_MILLISECONDS)
            self.page.locator(".rendered-comment-marker").wait_for(state="detached", timeout=SHOWN_MILLISECONDS)
            self.held_after_delete = held_comments(self.stack)

        with after.all:
            self.page.close()

        with it("Then story-review's file comments hold review/.context/story-map.md:L6-L7 with that comment, the same comment the source view keeps for those lines"):
            expect(self.held).to(equal([(6, 7, PERSON_GOALS)]))

        with it("And a comment marker shows beside Handle Ticket Deletion on the rendered page, not sent"):
            expect([SELECTED_FROM in self.marked_line, self.marker.get_attribute("class")]).to(equal([True, "rendered-comment-marker is-not_sent"]))

        with it("And the Person can open, edit, delete and send it from that marker as from the source view's"):
            expect((self.card_words, self.held_after_delete)).to(equal((PERSON_GOALS, [])))
