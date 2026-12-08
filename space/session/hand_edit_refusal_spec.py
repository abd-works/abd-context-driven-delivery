"""A session asked about the agent's hand edit of a file, before the edit runs, as the chat bar asks it."""

from expects import contain, equal, expect
from mamba import before, description, it

from space.kanban.changed_artifact_examples import README, STORY_MAP, checkout_flow_of, seed_checkout_flow


with description("A session asked about the agent's hand edit of a file") as self:
    with before.all:
        self.session = checkout_flow_of(seed_checkout_flow())

    with it("should refuse an edit of the story map, naming the node tools that change it"):
        expect(self.session.hand_edit_refusal(STORY_MAP)).to(contain("epic.new_story"))

    with it("should allow an edit of a file no practice's node tools write"):
        expect(self.session.hand_edit_refusal(README)).to(equal(""))
