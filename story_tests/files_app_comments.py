"""Comments on the Files app's rendered story map, in a real browser on the Files app served for real
(files_app_browser.FilesStack): what the browser tier of Add Comment To Node Or Edge In Any Window and Send Comments To
Chat As Draft runs on. A selection on story-review's rendered story map is kept by the real cdd server as a file comment
on the lines it was drawn from (file-comments.add), and sent to the chat that opened the page (file-comments.send), which
a chat checking in with that server takes from its mailbox. No Claude chat runs here: what the chat takes is what its
chat bar would put in its prompt or run."""

import json
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from files_app_browser import REVIEW_MAP, SHOWN_MILLISECONDS, STORY_MAP_FIDELITIES, STORY_REVIEW, FilesStack
from harness.mcp.spec_support import SpecChat

# Seed: the chat that opened the Files app, checked in with the cdd server as its chat bar checks in.
LENS_CHAT = "lens-chat"
# Interaction: the text a person selects, from Handle Ticket Deletion to Delete Ticket, drawn from lines 6 and 7 of
# story-review's story map, and the story Process Ticket Archive.
SELECTED_FROM, SELECTED_TO = "Handle Ticket Deletion", "Delete Ticket"
SELECTED_ANCHOR = f"{REVIEW_MAP}:L6-L7"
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


def opened_by_lens_chat(stack: FilesStack):
    """The Files app on story-review's story map, opened by lens-chat on review/.context/story-map.md, rendered."""
    page = stack.browser.new_page(viewport={"width": 1600, "height": 900})
    named = {"files": STORY_REVIEW, "fidelity": STORY_MAP_FIDELITIES, "project": str(stack.project), "chat": LENS_CHAT, "file": REVIEW_MAP}
    page.goto(f"http://127.0.0.1:{stack.port}/?{urllib.parse.urlencode(named)}")
    page.locator(".markdown-page.is-commentable [data-source-line]").first.wait_for(state="attached", timeout=SHOWN_MILLISECONDS)
    return page


def checked_in(stack: FilesStack) -> list[dict]:
    """What lens-chat takes as it checks in, as its chat bar does every second. The browser holds this thread's event
    loop, so the chat calls the cdd server from a thread of its own."""
    chat = SpecChat(stack.cdd, stack.project, LENS_CHAT)
    with ThreadPoolExecutor(1) as pool:
        return pool.submit(chat.answer, "chat.check_in", chat=LENS_CHAT, is_busy=False, name="Lens", folder=str(stack.project)).result()


def commented(page, start: str, end: str, words: str, keep: str) -> None:
    """Comment words on the text from start to end, through the right-click menu, kept with keep (Add or Add and send)."""
    x, y = page.evaluate(SELECT, [start, end])
    page.mouse.click(x, y, button="right")
    page.get_by_role("menuitem", name="Add comment").click()
    box = page.get_by_role("group", name="New comment")
    box.get_by_label("Comment").fill(words)
    box.get_by_role("button", name=keep, exact=True).click()
    box.wait_for(state="detached", timeout=SHOWN_MILLISECONDS)


def held_comments(stack: FilesStack) -> list[dict]:
    held = stack.project / ".sessions" / STORY_REVIEW / "file-comments.json"
    return json.loads(held.read_text(encoding="utf-8"))["comments"] if held.is_file() else []


def taken_with(taken: list[dict], words: str) -> list[str]:
    """The kinds of the messages the chat took that hold words."""
    return [message["kind"] for message in taken if words in message["text"]]
