"""Each pane's header in a narrow page, in a real browser on the master app served for real
(guidance_page_browser.GuidancePageStack): the title gives way, then the header wraps, and the sync toggle and the close
button stay whole inside their pane. A stylesheet read in a unit test cannot see layout, so this checks the boxes the
browser draws. The case it proves is the one found on the lead's walk of the served 9548a9018 (card f869bdccf9f7): a
Knowledge Graph pane about 174 px wide, whose close button ended 6 px outside it. Here the four panes the page opens with
share the page, the Knowledge Graph's no wider than that."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents[3].iterdir() if folder.name == "story_tests")))

from expects import be_below_or_equal, equal, expect
from guidance_page_browser import GuidancePageStack, pressed
from mamba import after, before, context, description, it

NARROW_PAGE = {"width": 520, "height": 900}
KNOWLEDGE_GRAPH = "Knowledge Graph"
# The widest Knowledge Graph pane the walk found its close button outside of, with a few pixels to spare.
NARROW_PANE = 180
# Each pane's box, its sync toggle's and its close button's, read in one call so a pane drawn again between reads
# cannot leave a stale handle. A pane with no sync toggle has none.
BOXES = """() => Object.fromEntries([...document.querySelectorAll('.pane')].map(pane => {
  const box = part => { const r = part && part.getBoundingClientRect(); return r && r.width ? [r.left, r.right] : null }
  return [pane.getAttribute('aria-label'), {pane: box(pane), sync: box(pane.querySelector('.pane-sync')), off: box(pane.querySelector('.pane-off'))}]
}))"""


def _inside(pane: list[float], part: list[float] | None) -> bool:
    """Whether part's left and right edges lie inside pane's, to the pixel."""
    return part is not None and part[0] >= pane[0] and part[1] <= pane[1] + 0.5


with description("each pane's header") as self:
    with before.all:
        self.stack = GuidancePageStack()

    with after.all:
        if getattr(self, "stack", None) is not None:
            self.stack.close()

    with context("with the Knowledge Graph on among the panes the page opens with, in a page 520 px wide"):
        with before.all:
            self.page = self.stack.open()
            if KNOWLEDGE_GRAPH not in pressed(self.page, "pane"):
                self.page.locator(".pane-toggle", has_text=KNOWLEDGE_GRAPH).click()
            self.page.locator(f'.pane[aria-label="{KNOWLEDGE_GRAPH}"] .pane-sync button').first.wait_for()
            self.page.set_viewport_size(NARROW_PAGE)
            self.page.wait_for_timeout(300)
            self.boxes = self.page.evaluate(BOXES)

        with it("should draw the Knowledge Graph's pane as narrow as the walk found it"):
            pane = self.boxes[KNOWLEDGE_GRAPH]["pane"]
            expect(pane[1] - pane[0]).to(be_below_or_equal(NARROW_PANE))

        with it("should keep every pane's close button inside its pane"):
            inside = {name: _inside(boxes["pane"], boxes["off"]) for name, boxes in self.boxes.items()}
            expect(inside).to(equal({name: True for name in self.boxes}))

        with it("should keep the sync toggle of every pane that has one inside its pane"):
            inside = {name: _inside(boxes["pane"], boxes["sync"]) for name, boxes in self.boxes.items() if boxes["sync"] is not None}
            expect(inside).to(equal({name: True for name in inside}))
