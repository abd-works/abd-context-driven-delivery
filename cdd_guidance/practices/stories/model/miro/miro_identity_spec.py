"""A story map drawn for a Miro board carries each epic's and story's identity on its card, so the board read back is
known to hold the same nodes as the markdown it was drawn from."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.identified_story_map import drawn_identities, identified_story_map
from cdd_guidance.practices.stories.model.miro.nodes import MiroStoryMap


with description("a story map drawn for a Miro board") as self:
    with context("whose epics and stories carry identities"):
        with before.all:
            self.story_map = identified_story_map()
            self.svg = MiroStoryMap().render(self.story_map)

        with it("should write each identity on its card as data-cdd-id"):
            expect(self.svg).to(contain(f'data-cdd-id="{self.story_map.epics[0].identity}"'))

        with it("should read back every epic and story with the identity it was drawn with"):
            expect(drawn_identities(MiroStoryMap().parse(self.svg))).to(equal(drawn_identities(self.story_map)))
