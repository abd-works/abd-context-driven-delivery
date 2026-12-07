"""A story map's drawing, edited by a person, rendered back over the markdown it was drawn from, in a session: the
render takes what the person changed in the drawing, a card renamed or dragged under another sub-epic, and keeps the
words and links only the markdown held. Heavy: each example renders through the Render action in a session of a
throwaway project, which builds that session's knowledge graph."""

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.actions.render.render import Render
from cdd_guidance.practices.stories.model.drawio.nodes import DrawIOStoryMap
from harness.agent_tools.tool_call import ToolCall
from space.session.spec_support.throwaway_project import ThrowawayProject

_STORY_MAP = """---
fidelity: [discovery]
artifact: [story-map]
---

# Story Map — Tiny

Intro prose the person wrote.

# (E) Sell Books <!-- id:ep-aaaaaa -->

A sentence under the epic.

## (E) Take Orders <!-- id:ep-bbbbbb -->

### (S) Customer --> [Place Order](../story_tests/sell-books/take-orders/take_orders_story.test.md#story-place-order) <!-- id:st-cccccc -->

A sentence under the story.

### (S) Customer --> Cancel Order <!-- id:st-dddddd -->

## (E) Ship Orders <!-- id:ep-eeeeee -->

### (S) Clerk --> [Pack Order](../shop/pack_order_spec.py) <!-- id:st-ffffff -->

## (E) Bill Orders <!-- id:ep-gggggg -->

### (S) Clerk --> Send Bill <!-- id:st-hhhhhh -->

## Scope boundary

Nothing about refunds.
"""


def _cell(drawing: str, identity: str):
    return next(cell for cell in DrawIOStoryMap()._placed_cells(drawing) if cell.identity == identity)


with description("a story map's drawing a person edited, rendered back over its markdown in a session") as self:
    with before.each:
        self.project = ThrowawayProject()
        self.folder = self.project.root / ".context"
        self.folder.mkdir()
        self.markdown = self.folder / "story-map.md"
        self.markdown.write_text(_STORY_MAP, encoding="utf-8")
        # The story file Place Order is written in holds no other story, so the graph links it without the anchor.
        story_tests = self.project.root / "story_tests" / "sell-books" / "take-orders"
        story_tests.mkdir(parents=True)
        (story_tests / "take_orders_story.test.md").write_text("## Story: Place Order <!-- id:st-cccccc -->\n", encoding="utf-8")
        (self.project.root / "shop").mkdir()
        (self.project.root / "shop" / "pack_order_spec.py").write_text("", encoding="utf-8")
        self.action = Render().for_call(ToolCall({}, self.project.root))
        self.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
        self.drawing = self.folder / "story-map.drawio"
        self.drawn = self.drawing.read_text(encoding="utf-8")

    with after.each:
        self.project.close()

    def _rendered_back(self, drawing: str) -> str:
        self.drawing.write_text(drawing, encoding="utf-8")
        self.action.render("stories-story-map", format="markdown", paths=[".context/story-map.drawio"], source="drawio")
        return self.markdown.read_text(encoding="utf-8")

    with context("with a card renamed"):
        with it("should write the story under its new name, with the identity it had"):
            written = self._rendered_back(self.drawn.replace('label="Cancel Order"', 'label="Cancel Placed Order"'))
            expect(written).to(contain("### (S) Customer --> Cancel Placed Order <!-- id:st-dddddd -->"))

    with context("with a card dragged under another sub-epic"):
        with it("should write the story under the sub-epic it was dragged to"):
            cancel, pack = _cell(self.drawn, "st-dddddd"), _cell(self.drawn, "st-ffffff")
            dragged = self.drawn.replace(f'x="{int(cancel.x)}" y="{int(cancel.y)}"', f'x="{int(pack.x) + 5}" y="{int(pack.y)}"')
            written = self._rendered_back(dragged)
            placed = written.index("Cancel Order <!-- id:st-dddddd -->")
            expect(written.index("## (E) Ship Orders") < placed < written.index("## (E) Bill Orders")).to(equal(True))

    # Exploratory testing, Prism-2 (card ca31a9e44653): a trip through draw.io and back wrote the graph's links over the
    # person's, dropping the anchor of a link to a file holding one story and pointing a story at another file.
    with context("with nothing changed"):
        with it("should write the markdown back as the person wrote it, links and all"):
            expect(self._rendered_back(self.drawn)).to(equal(_STORY_MAP))

    # Exploratory testing, quill-04 (card 161ac1a26795): a story moved in the markdown since the drawing was laid out
    # was drawn back where the old drawing had its card, so the trip to draw.io and back moved it again.
    with context("drawn again after a story was moved in the markdown"):
        with it("should draw the story under the sub-epic the markdown moved it to"):
            moved = _STORY_MAP.replace("### (S) Customer --> Cancel Order <!-- id:st-dddddd -->\n\n", "").replace(
                "## (E) Bill Orders", "### (S) Customer --> Cancel Order <!-- id:st-dddddd -->\n\n## (E) Bill Orders")
            self.markdown.write_text(moved, encoding="utf-8")
            self.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
            written = self._rendered_back(self.drawing.read_text(encoding="utf-8"))
            placed = written.index("Cancel Order <!-- id:st-dddddd -->")
            expect(written.index("## (E) Ship Orders") < placed < written.index("## (E) Bill Orders")).to(equal(True))
