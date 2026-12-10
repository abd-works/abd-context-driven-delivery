"""*QueuePage* is a chat's prompt queue drawn as one HTML page the person can open anywhere, such as on another device
over Remote Control: each robot with its cards, each card with its steps, and the decisions waiting on the person. The
page needs no server: its buttons copy the CDD tool call they stand for, which the person pastes into the chat."""
from __future__ import annotations

import json
from pathlib import Path

TEMPLATE = Path(__file__).with_name("queue_page.html")
"""The page the queue is drawn into: its script reads the queue from DATA."""

QUEUE_MARK = "/*QUEUE*/null"
"""Where the template's script takes the queue's data."""

PAGE_NAME = "queue-display.html"
"""The page's name, beside the queue's own file."""


class QueuePage:
    """One queue's page, from the data queue.show_whole answers."""

    def __init__(self, data: dict) -> None:
        self._data = data

    @property
    def html(self) -> str:
        """The page with the queue in its script. A closing tag in a card's text is written as <\\/ so it stays inside
        the script, which reads it back as </."""
        held = json.dumps(self._data, ensure_ascii=False).replace("</", "<\\/")
        return TEMPLATE.read_text(encoding="utf-8").replace(QUEUE_MARK, held, 1)

    def write(self, folder: Path) -> Path:
        """Write the page into folder and answer where."""
        page = folder / PAGE_NAME
        page.write_text(self.html, encoding="utf-8")
        return page
