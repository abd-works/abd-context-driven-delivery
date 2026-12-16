"""Each pane's header in a narrow page, in a real browser on the master app served for real
(guidance_page_browser.GuidancePageStack): the title gives way, the actions wrap, and the sync toggle and the close
button stay whole inside their pane. A stylesheet read in a unit test cannot see layout, so this checks the boxes the
browser draws (card 2fefc9db19a7: at a 520 px page the Knowledge Graph's close button lay outside its pane)."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents[3].iterdir() if folder.name == "story_tests")))

from expects import equal, expect
from guidance_page_browser import GuidancePageStack, pressed
from mamba import after, before, context, description, it

NARROW_PAGE = {"width": 520, "height": 900}
KNOWLEDGE_GRAPH = "Knowledge Graph"


def _inside(pane: dict, part: dict | None) -> bool:
    """Whether part's box lies whole inside pane's, to the pixel."""
    return part is not None and part["x"] >= pane["x"] and part["x"] + part["width"] <= pane["x"] + pane["width"] + 0.5


with description("each pane's header") as self:
    with before.all:
        self.stack = GuidancePageStack()

    with after.all:
        if getattr(self, "stack", None) is not None:
            self.stack.close()

    with context("with the Knowledge Graph on, in a page 520 px wide"):
        with before.all:
            self.page = self.stack.open()
            if KNOWLEDGE_GRAPH not in pressed(self.page, "pane"):
                self.page.get_by_label(KNOWLEDGE_GRAPH, exact=True).click()
            self.page.locator(f'.pane[aria-label="{KNOWLEDGE_GRAPH}"] .pane-sync button').first.wait_for()
            self.page.set_viewport_size(NARROW_PAGE)
            self.panes = self.page.locator(".pane").all()

        with it("should keep every pane's close button inside its pane"):
            inside = {pane.get_attribute("aria-label"): _inside(pane.bounding_box(), pane.locator(".pane-off").bounding_box()) for pane in self.panes}
            expect(inside).to(equal({name: True for name in inside}))

        with it("should keep every pane's sync toggle inside its pane"):
            inside = {pane.get_attribute("aria-label"): _inside(pane.bounding_box(), pane.locator(".pane-sync").bounding_box()) for pane in self.panes}
            expect(inside).to(equal({name: True for name in inside}))
