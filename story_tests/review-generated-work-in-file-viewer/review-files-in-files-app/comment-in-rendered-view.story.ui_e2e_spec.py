"""Comment On Text Selected In The Rendered View, and Send fixes directly, in a real browser on the Files app served for
real (files_app_browser.FilesStack): a selection on story-review's rendered story map is kept by the real cdd server as a
file comment on the lines it was drawn from (file-comments.add), marked on the page, and sent to the chat that opened the
page (file-comments.send), which a chat checking in with that server takes from its mailbox: as a fill, for the person to
edit in its prompt, until Send fixes directly is turned on in the page's head (board.set_sends_fixes_directly), then as a
command. No Claude chat runs here: what the chat takes is what its chat bar would put in its prompt or run.

Scenarios: review_files_in_files_app_story.test.md, Add Comment To File Selection (Comment on text selected in the
rendered view) and Send File Comments To Chat (Send a comment straight to the chat while fixes send directly)."""

import json
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it

from files_app_browser import REVIEW_MAP, SHOWN_MILLISECONDS, STORY_REVIEW, FilesStack
from harness.mcp.spec_support import SpecChat

# Seed: the chat that opened the Files app, checked in with the cdd server as its chat bar checks in.
LENS_CHAT = "lens-chat"
FIDELITY = "stories-story-map"
# Interaction: the words a person comments with, on the text they selected from Handle Ticket Deletion to Delete Ticket,
# drawn from lines 6 and 7 of story-review's story map.
PERSON_GOALS = "name these as person goals"
SELECTED_FROM, SELECTED_TO = "Handle Ticket Deletion", "Delete Ticket"
SELECTED_ANCHOR = f"{REVIEW_MAP}:L6-L7"
# Interaction: the comments sent to the chat, one while Send fixes directly is off and one once it is on.
TO_EDIT = "rename to Remove Ticket"
TO_RUN = "drop Archive here"
ARCHIVE = "Process Ticket Archive"

# Selects the text from the start of start's words to the end of end's, on the rendered page's own lines, as a drag does,
# and answers the middle of its first line, where the person right-clicks.
SELECT = """([start, end]) => {
    const page = document.querySelector('.markdown-page.is-commentable')
    const walker = document.createTreeWalker(page, NodeFilter.SHOW_TEXT)
    const texts = []
    for (let node = walker.nextNode(); node; node = walker.nextNode()) texts.push(node)
    const first = texts.find(node => node.textContent.includes(start))
    const last = texts.filter(node => node.textContent.includes(end)).at(-1)
    const range = document.createRange()
    range.setStart(first, first.textContent.indexOf(start))
    range.setEnd(last, last.textContent.lastIndexOf(end) + end.length)
    const selection = window.getSelection()
    selection.removeAllRanges()
    selection.addRange(range)
    const shown = range.getClientRects()[0]
    return [shown.left + shown.width / 2, shown.top + shown.height / 2]
}"""


def _opened(stack: FilesStack):
    """The Files app on story-review's story map, opened by lens-chat on review/.context/story-map.md, rendered."""
    page = stack.browser.new_page(viewport={"width": 1600, "height": 900})
    named = {"files": STORY_REVIEW, "fidelity": FIDELITY, "project": str(stack.project), "chat": LENS_CHAT, "file": REVIEW_MAP}
    page.goto(f"http://127.0.0.1:{stack.port}/?{urllib.parse.urlencode(named)}")
    page.locator(".markdown-page.is-commentable [data-source-line]").first.wait_for(state="attached", timeout=SHOWN_MILLISECONDS)
    return page


def _checked_in(stack: FilesStack) -> list[dict]:
    """What lens-chat takes as it checks in, as its chat bar does every second. The browser holds this thread's event
    loop, so the chat calls the cdd server from a thread of its own."""
    chat = SpecChat(stack.cdd, stack.project, LENS_CHAT)
    with ThreadPoolExecutor(1) as pool:
        return pool.submit(chat.answer, "chat.check_in", chat=LENS_CHAT, is_busy=False, name="Lens", folder=str(stack.project)).result()


def _commented(page, start: str, end: str, words: str, keep: str) -> None:
    """Comment words on the text from start to end, through the right-click menu, kept with keep (Add or Add and send)."""
    x, y = page.evaluate(SELECT, [start, end])
    page.mouse.click(x, y, button="right")
    page.get_by_role("menuitem", name="Add comment").click()
    box = page.get_by_role("group", name="New comment")
    box.get_by_label("Comment").fill(words)
    box.get_by_role("button", name=keep, exact=True).click()
    box.wait_for(state="detached", timeout=SHOWN_MILLISECONDS)


def _held_comments(stack: FilesStack) -> list[dict]:
    held = stack.project / ".sessions" / STORY_REVIEW / "file-comments.json"
    return json.loads(held.read_text(encoding="utf-8"))["comments"] if held.is_file() else []


def _taken_with(taken: list[dict], words: str) -> list[str]:
    """The kinds of the messages the chat took that hold words."""
    return [message["kind"] for message in taken if words in message["text"]]


with description("Story: Add Comment To File Selection, and Send File Comments To Chat, in the rendered view") as self:
    with before.all:
        self.stack = FilesStack()
        _checked_in(self.stack)

    with after.all:
        self.stack.close()

    with context("Scenario: Comment on text selected in the rendered view"):
        with before.all:
            self.page = _opened(self.stack)
            _commented(self.page, SELECTED_FROM, SELECTED_TO, PERSON_GOALS, "Add")
            self.marker = self.page.locator(".rendered-comment-marker").first
            self.marker.wait_for(timeout=SHOWN_MILLISECONDS)
            self.held = [(comment["start_line"], comment["end_line"], comment["text"]) for comment in _held_comments(self.stack)]
            self.marked_line = self.marker.evaluate("marker => marker.parentElement.textContent")
            self.marker.click()
            self.card = self.page.get_by_role("group", name=f"Comment on {SELECTED_ANCHOR}")
            self.card.wait_for(timeout=SHOWN_MILLISECONDS)
            self.card_words = self.card.get_by_label("Comment").input_value()

        with after.all:
            self.page.close()

        with it("Then story-review's file comments hold review/.context/story-map.md:L6-L7 with that comment, the same comment the source view keeps for those lines"):
            expect(self.held).to(equal([(6, 7, PERSON_GOALS)]))

        with it("And a comment marker shows beside Handle Ticket Deletion on the rendered page, not sent"):
            expect([SELECTED_FROM in self.marked_line, self.marker.get_attribute("class")]).to(equal([True, "rendered-comment-marker is-not_sent"]))

        with it("And the Person can open it from that marker as from the source view's"):
            expect(self.card_words).to(equal(PERSON_GOALS))

    with context("Scenario: Send a comment straight to the chat while fixes send directly"):
        with before.all:
            self.page = _opened(self.stack)
            _checked_in(self.stack)
            _commented(self.page, SELECTED_TO, SELECTED_TO, TO_EDIT, "Add and send")
            self.while_off = _taken_with(_checked_in(self.stack), TO_EDIT)
            switch = self.page.get_by_role("switch")
            switch.click()
            self.page.wait_for_function("() => document.querySelector('.sends-directly input').checked", timeout=SHOWN_MILLISECONDS)
            self.kept = json.loads((self.stack.project / ".sessions" / "_board.json").read_text(encoding="utf-8"))
            _commented(self.page, ARCHIVE, ARCHIVE, TO_RUN, "Add and send")
            self.while_on = _taken_with(_checked_in(self.stack), TO_RUN)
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
