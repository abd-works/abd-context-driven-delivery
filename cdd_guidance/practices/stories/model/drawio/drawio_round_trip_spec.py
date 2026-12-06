"""Mamba spec: a story map drawn in draw.io reads back as the same map.

A draw.io story map holds epics, stories, their kind, and their actors; scenarios live in the story files."""

from expects import be_a, contain, contain_exactly, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.drawio.nodes import DrawIOStoryMap
from cdd_guidance.practices.stories.model.fixtures.round_trip_story_map import outline, round_trip_story_map
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.model.story_map import Epic, Story, StoryMap, StoryType
from harness.guidance.kept_drawing import KeptDrawing
from harness.guidance.practice_formats import Written


def _nested_four_levels() -> StoryMap:
    """A top-level epic with sub-epics nested three deep, each epic holding one story with its own actor."""
    story_map = StoryMap()
    holder = Epic("Top", 1)
    story_map.epics.append(holder)
    for level, name in enumerate(["Top", "Level One", "Level Two", "Level Three"]):
        if level:
            child = Epic(name, 1)
            holder.epics.append(child)
            holder = child
        story = Story(f"{name} Story", 1, StoryType.USER)
        story.actors = [f"Actor {level}"]
        holder.stories.append(story)
    return story_map


with description("a story map drawn in draw.io") as self:
    with before.each:
        self.story_map = round_trip_story_map()
        self.drawing = DrawIOStoryMap().render(self.story_map)
        self.read = DrawIOStoryMap().parse(self.drawing)

    with it("should draw each story with its own kind"):
        expect('style="story:system;' in self.drawing).to(equal(True))

    with it("should read back every epic, story held by any epic, kind, and actor"):
        expect(outline(self.read, with_scenarios=False)).to(equal(outline(self.story_map, with_scenarios=False)))

    with it("should copy itself as a draw.io story map"):
        expect(self.read.clone()).to(be_a(DrawIOStoryMap))

    with context("that nests sub-epics four levels deep"):
        with before.each:
            self.nested = _nested_four_levels()
            self.nested_read = DrawIOStoryMap().parse(DrawIOStoryMap().render(self.nested))

        with it("should draw the actor above the story of the deepest sub-epic"):
            expect('value="Actor 3"' in DrawIOStoryMap().render(self.nested)).to(equal(True))

        with it("should read back every level's epic, story, and actor"):
            expect(outline(self.nested_read, with_scenarios=False)).to(equal(outline(self.nested, with_scenarios=False)))


_FIRST_MAP = """# (E) Sell Books
## (E) Take Orders
### (S) Customer --> Place Order
### (S) Customer --> Cancel Order
"""

_GROWN_MAP = """# (E) Sell Books
## (E) Take Orders
### (S) Customer --> Place Order
### (S) Customer --> Cancel Order
### (S) Customer --> Track Order
## (E) Ship Orders
### (S) Clerk --> Pack Order
"""


def _drawn(markdown: str, previous: str | None = None) -> str:
    return DrawIOStoryMap().render(MarkdownStoryMap().parse(markdown), Written(previous))


with description("a story map in markdown drawn again after it grew") as self:
    with before.each:
        self.grown = MarkdownStoryMap().parse(_GROWN_MAP)
        self.redrawn = _drawn(_GROWN_MAP, previous=_drawn(_FIRST_MAP))
        self.read = DrawIOStoryMap().parse(self.redrawn)

    with context("with a story added to a sub-epic the first drawing already held"):
        with it("should read the added story back under the sub-epic it was written in"):
            expect(outline(self.read, with_scenarios=False)).to(equal(outline(self.grown, with_scenarios=False)))

        with it("should widen the kept sub-epic to cover its added story"):
            placed = {cell.cell_id: cell for cell in DrawIOStoryMap()._placed_cells(self.redrawn)}
            expect(placed["sell-books/take-orders"].spans(placed["sell-books/take-orders/track-order"].center)).to(equal(True))

    with context("with the added story left outside every sub-epic, as a drawing made before the fix has it"):
        with before.each:
            narrow = self.redrawn.replace('width="170"', 'width="110"', 1)
            self.read_narrow = DrawIOStoryMap().parse(narrow)

        with it("should place the story under the sub-epic its cell's id names"):
            expect(outline(self.read_narrow, with_scenarios=False)).to(equal(outline(self.grown, with_scenarios=False)))

    with context("with a story a person dragged under another sub-epic"):
        with before.each:
            cells = {cell.cell_id: cell for cell in DrawIOStoryMap()._placed_cells(self.redrawn)}
            pack = cells["sell-books/ship-orders/pack-order"]
            cancel = cells["sell-books/take-orders/cancel-order"]
            moved = self.redrawn.replace(f'x="{int(cancel.x)}" y="{int(cancel.y)}"', f'x="{int(pack.x) + 5}" y="{int(pack.y)}"')
            ship = DrawIOStoryMap().parse(moved).epics[0].epics[1]
            self.ship_stories = [story.name for story in ship.stories]

        with it("should read the story under the sub-epic it was dragged to"):
            expect(self.ship_stories).to(equal(["Pack Order", "Cancel Order"]))


_PERSONS_MAP = """# (E) Sell Books <!-- id:ep-aaaaaa -->

## (E) Take Orders <!-- id:ep-bbbbbb -->

### (S) Customer --> Place Order <!-- id:st-cccccc -->

### (S) Customer --> Cancel Order <!-- id:st-dddddd -->

## (E) Ship Orders <!-- id:ep-eeeeee -->

### (S) Clerk --> Pack Order <!-- id:st-ffffff -->

## Scope boundary

Nothing about refunds.
"""


def _read_back_over(markdown: str, edited=lambda drawing, cells: drawing) -> str:
    """markdown drawn, the drawing edited as edited says, and read back to markdown over markdown."""
    drawing = DrawIOStoryMap().render(MarkdownStoryMap().parse(markdown))
    cells = {cell.cell_id: cell for cell in DrawIOStoryMap()._placed_cells(drawing)}
    return MarkdownStoryMap().render(DrawIOStoryMap().parse(edited(drawing, cells)), Written(markdown))


def _moved(drawing: str, cell, x: float, y: float) -> str:
    return drawing.replace(f'x="{int(cell.x)}" y="{int(cell.y)}"', f'x="{int(x)}" y="{int(y)}"')


def _cancel_dragged_beside_pack(drawing: str, cells) -> str:
    """Cancel Order's card, without its actor, dragged beside Pack Order, the map's last story."""
    pack = cells["sell-books/ship-orders/pack-order"]
    return _moved(drawing, cells["sell-books/take-orders/cancel-order"], pack.x + 5, pack.y)


# Exploratory testing, Quill-1 (card 61ed82c4af64), found fixing Prism-3.
with description("a story map's drawing read back over the markdown it was drawn from") as self:
    with context("with nothing changed, the markdown having no title or front matter"):
        with it("should write the markdown back as the person wrote it, in no new document"):
            expect(_read_back_over(_PERSONS_MAP)).to(equal(_PERSONS_MAP))

    with context("with a card dragged, without its actor, after the map's last story"):
        with before.each:
            self.written = _read_back_over(_PERSONS_MAP, _cancel_dragged_beside_pack)

        with it("should write the story above the sections that follow the map"):
            expect(self.written.index("Cancel Order") < self.written.index("## Scope boundary")).to(equal(True))

        with it("should keep the story's actor, which its actor cell names it by"):
            expect(self.written).to(contain("### (S) Customer --> Cancel Order <!-- id:st-dddddd -->"))

        with it("should keep the sections that follow the map as the person wrote them"):
            expect(self.written.endswith("## Scope boundary\n\nNothing about refunds.\n")).to(equal(True))


# Exploratory testing, quill-04: the drawing beside a story map was laid out when the map held its stories elsewhere,
# and drawing the markdown again kept each card where it stood, so the drawing read back with the old parents, order
# and actors rather than the markdown's.
_DRAWN_BEFORE = """# (E) Sell Books <!-- id:ep-aaaaaa -->
## (E) Take Orders <!-- id:ep-bbbbbb -->
### (S) Customer --> Place Order <!-- id:st-cccccc -->
## (E) Ship Orders <!-- id:ep-eeeeee -->
### (S) Clerk --> Pack Order <!-- id:st-ffffff -->
### (S) Customer --> Cancel Order <!-- id:st-dddddd -->
"""
_WRITTEN_SINCE = """# (E) Sell Books <!-- id:ep-aaaaaa -->
## (E) Take Orders <!-- id:ep-bbbbbb -->
### (S) Customer --> Cancel Order <!-- id:st-dddddd -->
### (S) Customer --> Place Order <!-- id:st-cccccc -->
## (E) Ship Orders <!-- id:ep-eeeeee -->
### (S) Clerk --> Pack Order <!-- id:st-ffffff -->
"""


with description("a story map in markdown drawn over a drawing laid out when its stories stood elsewhere") as self:
    with before.each:
        self.written = MarkdownStoryMap().parse(_WRITTEN_SINCE)
        self.read = DrawIOStoryMap().parse(_drawn(_WRITTEN_SINCE, previous=_drawn(_DRAWN_BEFORE)))

    with it("should read back every story under the sub-epic, in the order and with the actor the markdown gives"):
        expect(outline(self.read, with_scenarios=False)).to(equal(outline(self.written, with_scenarios=False)))


# Exploratory testing, tenon-01: a story taken out of the markdown kept its card in the drawing, but its actor cell was
# named as dropped, "drawn again as" the actor of another story that says the same words.
_BOTH_STORIES = """# (E) Sell Books <!-- id:ep-aaaaaa -->
## (E) Take Orders <!-- id:ep-bbbbbb -->
### (S) Customer --> Cancel Order <!-- id:st-cccccc -->
### (S) Customer --> Pay By Card <!-- id:st-dddddd -->
"""


with description("a story map drawn over a drawing that held a story the markdown has since taken out") as self:
    with before.each:
        drawn_before = _drawn(_BOTH_STORIES)
        taken_out = _BOTH_STORIES.replace("### (S) Customer --> Cancel Order <!-- id:st-cccccc -->\n", "")
        self.kept = KeptDrawing(drawn_before, _drawn(taken_out, previous=drawn_before), True).reshaped()

    with it("should keep the taken-out story's actor with its card, paired with no other story's actor"):
        expect(self.kept.kept).to(contain_exactly("sell-books/take-orders/cancel-order/actor 'Customer'", "sell-books/take-orders/cancel-order 'Cancel Order'"))

    with it("should name nothing dropped"):
        expect(self.kept.dropped).to(equal([]))
