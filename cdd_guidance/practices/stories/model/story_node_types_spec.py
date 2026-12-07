"""Stories' node types: the relationships its reading records itself, and the types a session's stories scope."""

from expects import contain, equal, expect
from mamba import before, description, it

from cdd_guidance.practices.stories.model.story_node_types import StoryNodeTypes


with description("Stories' node types"):
    with before.each:
        self.types = StoryNodeTypes()

    with it("should scope the story map's ten node types by a session's stories"):
        expect(len(self.types.scope_types)).to(equal(10))
        expect(self.types.scope_types).to(contain("Example"))

    with it("should leave every relationship a step's explicit links make to the Stories reading"):
        expect(self.types.read_kinds).to(contain("invokes", "observes", "demonstrates", "retrievedUsing"))
