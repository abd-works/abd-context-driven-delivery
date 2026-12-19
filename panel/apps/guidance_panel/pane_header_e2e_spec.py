"""Each pane's header in a narrow page, in a real browser on the master app served for real
(guidance_page_browser.GuidancePageStack): the title gives way, then the header wraps, and the sync toggle and the close
button stay whole inside their pane. A stylesheet read in a unit test cannot see layout, so this checks the boxes the
browser draws. The case it proves is the one found on the lead's walk of the served 9548a9018 (card f869bdccf9f7): a
Knowledge Graph pane about 174 px wide, whose close button ended 6 px outside it. Here the four panes the master app has
a UI for are turned on, and no other, so they share the page whatever panes it opens with, the Knowledge Graph's no
wider than that. Tab still reaches each part of a header in the order a person sees it: the pane's own actions, then
its sync toggle, then ✕ (card a4bd331c1230, from the review of f869bdccf9f7)."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents[3].iterdir() if folder.name == "story_tests")))

from expects import be_below_or_equal, equal, expect
from guidance_page_browser import GuidancePageStack, pressed
from mamba import after, before, context, description, it

NARROW_PAGE = {"width": 520, "height": 900}
# A phone-wide window, where the guidance panel's line is far wider than the window (card 48669ed1404d).
PHONE_PAGE = {"width": 390, "height": 800}
KNOWLEDGE_GRAPH = "Knowledge Graph"
# The panes the master app has a UI for (harness/panes/panes.py), the ones turned on here.
PANES_ON = (KNOWLEDGE_GRAPH, "File Explorer", "Content Viewer", "Node Editor")
# The widest Knowledge Graph pane the walk found its close button outside of, with a few pixels to spare.
NARROW_PANE = 180
# Each pane's box, its sync toggle's and its close button's, read in one call so a pane drawn again between reads
# cannot leave a stale handle. A pane with no sync toggle has none.
BOXES = """() => Object.fromEntries([...document.querySelectorAll('.pane')].map(pane => {
  const box = part => { const r = part && part.getBoundingClientRect(); return r && r.width ? [r.left, r.right] : null }
  return [pane.getAttribute('aria-label'), {pane: box(pane), sync: box(pane.querySelector('.pane-sync')), off: box(pane.querySelector('.pane-off'))}]
}))"""


# The part of the Knowledge Graph's header each control Tab reaches is in, from the header's first control until focus
# leaves the header: its actions, its sync toggle or its close button.
TAB_ORDER = """async (pane) => {
  const head = document.querySelector(`.pane[aria-label="${pane}"] .pane-head`)
  const parts = ['pane-actions', 'pane-sync', 'pane-off']
  const part = element => parts.find(name => element.classList.contains(name) || element.closest(`.${name}`)) || ''
  head.querySelector('button, input, select, [tabindex]:not([tabindex="-1"])').focus()
  return part(document.activeElement)
}"""


def _turn_on_only(page, wanted: tuple[str, ...]) -> None:
    """Turn on each pane of wanted and turn off every other, waiting until each switch shows it."""
    for name in page.locator(".pane-toggle").all_inner_texts():
        is_wanted = name in wanted
        if (name in pressed(page, "pane")) != is_wanted:
            page.locator(".pane-toggle", has_text=name).click()
            page.locator(f'.pane-toggle[aria-pressed="{str(is_wanted).lower()}"]', has_text=name).wait_for()


def _tab_order(page) -> list[str]:
    """The parts of the Knowledge Graph's header Tab reaches, in order, each part once, from its first control until
    focus leaves the header."""
    reached = [page.evaluate(TAB_ORDER, KNOWLEDGE_GRAPH)]
    inside = f'document.activeElement.closest(\'.pane[aria-label="{KNOWLEDGE_GRAPH}"] .pane-head\')'
    part = "['pane-actions', 'pane-sync', 'pane-off'].find(name => document.activeElement.closest('.' + name)) || ''"
    for _ in range(20):
        page.keyboard.press("Tab")
        if not page.evaluate(f"() => !!{inside}"):
            break
        reached.append(page.evaluate(f"() => {part}"))
    return [each for index, each in enumerate(reached) if each and (index == 0 or reached[index - 1] != each)]


def _inside(pane: list[float], part: list[float] | None) -> bool:
    """Whether part's left and right edges lie inside pane's, to the pixel."""
    return part is not None and part[0] >= pane[0] and part[1] <= pane[1] + 0.5


with description("each pane's header") as self:
    with before.all:
        self.stack = GuidancePageStack()

    with after.all:
        if getattr(self, "stack", None) is not None:
            self.stack.close()

    with context("with the four panes the master app has a UI for turned on, and no other, in a page 520 px wide"):
        with before.all:
            self.page = self.stack.open()
            _turn_on_only(self.page, PANES_ON)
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

        with it("should have Tab reach the Knowledge Graph's actions, then its sync toggle, then its close button"):
            expect(_tab_order(self.page)).to(equal(["pane-actions", "pane-sync", "pane-off"]))

    with context("with the four panes turned on in a window 390 px wide"):
        with before.all:
            self.page = self.stack.open()
            _turn_on_only(self.page, PANES_ON)
            self.page.set_viewport_size(PHONE_PAGE)
            self.page.wait_for_timeout(300)
            self.boxes = self.page.evaluate(BOXES)

        # Card 48669ed1404d: the row of panes took the guidance panel's width, 766 px, so the Content Viewer a link opened
        # a file in lay outside the window and the person saw nothing happen.
        with it("should draw every pane inside the window"):
            inside = {name: boxes["pane"][1] <= PHONE_PAGE["width"] + 0.5 for name, boxes in self.boxes.items()}
            expect(inside).to(equal({name: True for name in self.boxes}))
