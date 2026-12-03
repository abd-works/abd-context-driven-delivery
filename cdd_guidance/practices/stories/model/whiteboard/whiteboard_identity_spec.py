"""A story map drawn on a Claude Whiteboard keys each epic's and story's element by its identity, so the board read
back is known to hold the same nodes as the markdown it was drawn from, and a rename keeps the element it had."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.identified_story_map import drawn_identities, identified_story_map
from cdd_guidance.practices.stories.model.whiteboard.nodes import WhiteboardStoryMap


with description("a story map drawn on a Claude whiteboard") as self:
    with context("whose epics and stories carry identities"):
        with before.all:
            self.story_map = identified_story_map()
            self.board = WhiteboardStoryMap().render(self.story_map)

        with it("should read back every epic and story with the identity it was drawn with"):
            expect(drawn_identities(WhiteboardStoryMap().parse(self.board))).to(equal(drawn_identities(self.story_map)))

        with context("and a story renamed"):
            with before.all:
                renamed = identified_story_map()
                renamed.epics[0].stories[0].name = "Read Statement"
                self.drawn = WhiteboardStoryMap().copy_of(self.story_map)
                self.redrawn = WhiteboardStoryMap().copy_of(renamed)

            with it("should keep the element id the story had"):
                before_ids = [element.id for element in self.drawn.epics[0].stories[0].board_elements()]
                after_ids = [element.id for element in self.redrawn.epics[0].stories[0].board_elements()]
                expect(after_ids).to(equal(before_ids))
