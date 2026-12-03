"""A story map drawn in draw.io carries each epic's and story's identity on its cell, so the drawing read back is known
to hold the same nodes as the markdown it was drawn from, through a rename."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.drawio.nodes import DrawIOStoryMap
from cdd_guidance.practices.stories.model.fixtures.identified_story_map import drawn_identities, identified_story_map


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
