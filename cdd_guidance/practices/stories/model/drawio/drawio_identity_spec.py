"""A story map drawn in draw.io carries each epic's and story's identity on its cell, so the drawing read back is known
to hold the same nodes as the markdown it was drawn from, through a rename."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.drawio.nodes import DrawIOStoryMap
from cdd_guidance.practices.stories.model.fixtures.identified_story_map import drawn_identities, identified_story_map
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from harness.guidance.practice_formats import Written


with description("a story map drawn in draw.io") as self:
    with context("whose epics and stories carry identities"):
        with before.all:
            self.story_map = identified_story_map()
            self.drawing = DrawIOStoryMap().render(self.story_map)

        with it("should write each identity on its cell as cdd_id"):
            expect(self.drawing).to(contain(f'cdd_id="{self.story_map.epics[0].identity}"'))

        with it("should read back every epic and story with the identity it was drawn with"):
            expect(drawn_identities(DrawIOStoryMap().parse(self.drawing))).to(equal(drawn_identities(self.story_map)))

        with context("and a story renamed on the drawing"):
            with before.all:
                renamed = self.drawing.replace('label="Review Statement"', 'label="Read Statement"').replace('value="Review Statement"', 'value="Read Statement"')
                self.read = DrawIOStoryMap().parse(renamed)

            with it("should read the renamed story with the identity it had"):
                expect(self.read.epics[0].stories[0].identity).to(equal(self.story_map.epics[0].stories[0].identity))


_PLACED_MAP = """# (E) Manage Orders <!-- id:ep-aaaa01 -->
## (E) Place Orders <!-- id:ep-aaaa02 -->
### (S) Customer --> Place Order <!-- id:st-aaaa03 -->
### (S) Customer --> Track Order <!-- id:st-aaaa05 -->
"""


def _drawn(markdown: str, previous: str | None = None) -> str:
    return DrawIOStoryMap().render(MarkdownStoryMap().parse(markdown), Written(previous))


def _cell_of(drawing: str, identity: str):
    return next(cell for cell in DrawIOStoryMap()._placed_cells(drawing) if cell.identity == identity)


def _actor_of(drawing: str, identity: str):
    story = _cell_of(drawing, identity)
    return next(cell for cell in DrawIOStoryMap()._placed_cells(drawing) if cell.cell_id == f"{story.cell_id}/actor")


def _moved(drawing: str, identity: str, x: int, y: int) -> str:
    """The drawing with the card of identity, and the actor above it, moved by hand to x, y."""
    card, actor = _cell_of(drawing, identity), _actor_of(drawing, identity)
    moved = drawing.replace(f'x="{int(card.x)}" y="{int(card.y)}"', f'x="{x}" y="{y}"')
    return moved.replace(f'x="{int(actor.x)}" y="{int(actor.y)}"', f'x="{x}" y="{y - 40}"')


with description("a story map drawn again after a node was renamed") as self:
    with before.all:
        self.placed = _moved(_drawn(_PLACED_MAP), "st-aaaa05", 745, 845)

    with context("with the story whose card a person moved renamed"):
        with before.all:
            self.redrawn = _drawn(_PLACED_MAP.replace("Track Order", "Watch Order"), previous=self.placed)

        with it("should keep the card where the person placed it, by the identity it carries"):
            card = _cell_of(self.redrawn, "st-aaaa05")
            expect((card.text, card.x, card.y)).to(equal(("Watch Order", 745, 845)))

        with it("should keep the story's actor where the person placed it"):
            actor = _actor_of(self.redrawn, "st-aaaa05")
            expect((actor.x, actor.y)).to(equal((745, 805)))

    with context("with the sub-epic that holds the moved card renamed"):
        with before.all:
            self.redrawn = _drawn(_PLACED_MAP.replace("Place Orders", "Take Orders"), previous=self.placed)

        with it("should keep the card where the person placed it"):
            card = _cell_of(self.redrawn, "st-aaaa05")
            expect((card.x, card.y)).to(equal((745, 845)))
