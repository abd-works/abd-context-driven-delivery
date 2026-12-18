"""How each drawing of a story map writes an edit of its nodes (*EditWrite*, ``StoryNode.writes_edit_in``), the one answer
the write of each edit and the coverage of the node tools read: a drawing draws epics, stories and the thin slice's
increments, so it draws again a story's kind and actor and an increment's stories, and writes nothing of a scenario, a
step or an example, which no drawing holds."""

import time

from expects import be_empty, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import DRAWIO, EDIT_TARGET_SECONDS, FIRST, MAP, ONE_BOOK, OTHER_STORY, SCENARIOS, STORY, WHITEBOARD, Shop
from cdd_guidance.practices.stories.model.story_map import StoryNode
from harness.agent_tools.tool_call import ToolCall
from harness.graph.edit_write import EditWrite
from space.session.spec_support.spec_folders import SPEC_FOLDERS

DRAWINGS = ("drawio", "claude_artifact")


def answers(node, *edits: str) -> dict:
    """What node's writes_edit_in answers for each of edits in each drawing, by the edit."""
    return {edit: {node.writes_edit_in(drawing, edit) for drawing in DRAWINGS} for edit in edits}


def each(way: EditWrite, *edits: str) -> dict:
    return {edit: {way} for edit in edits}


with description("a story map's edits as its drawings write them") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.shop = shop = Shop()
        call = ToolCall({}, shop.project)
        self.story, self.increment = StoryNode.load(MAP, STORY, call=call), StoryNode.load(MAP, FIRST, call=call)
        self.scenario = StoryNode.load(SCENARIOS, ONE_BOOK, call=call)

    with after.all:
        self.made.remove()

    with context("of a story"):
        with it("should draw the story again for its kind and its actor"):
            expect(answers(self.story, "change_kind", "change_actor")).to(equal(each(EditWrite.DRAWN_AGAIN, "change_kind", "change_actor")))

        with it("should rename the story's cells, and take them off for its removal"):
            expect(answers(self.story, "rename", "remove")).to(equal({"rename": {EditWrite.RENAMED}, "remove": {EditWrite.REMOVAL}}))

        with it("should change no drawing for its description or for its scenarios moved to another file"):
            expect(answers(self.story, "edit_description", "move_scenarios_to")).to(equal(each(EditWrite.NOTHING, "edit_description", "move_scenarios_to")))

    with context("of an increment"):
        with it("should draw the increment again for each change of the stories it delivers"):
            edits = ("add_story", "remove_story", "change_story", "move_story")
            expect(answers(self.increment, *edits)).to(equal(each(EditWrite.DRAWN_AGAIN, *edits)))

    with context("of a scenario"):
        with it("should change no drawing, which draws no scenario"):
            edits = ("rename", "new_step", "remove", "make_outline")
            expect(answers(self.scenario, *edits)).to(equal(each(EditWrite.NOTHING, *edits)))

    with context("made through their node tools"):
        with before.all:
            self.took = {}
            for tool, path, arguments in (
                ("story.change_kind", STORY, {"kind": "system"}),
                ("story.change_actor", STORY, {"actor": "Clerk"}),
                ("increment.add_story", FIRST, {"story": {"file": MAP, "read_path": OTHER_STORY}}),
            ):
                started = time.perf_counter()
                self.shop.call(tool, file=MAP, read_path=path, **arguments)
                self.took[tool] = time.perf_counter() - started

        with it("should draw the story's new actor in each drawing"):
            expect({drawing: "Clerk" in self.shop.text(drawing) for drawing in (DRAWIO, WHITEBOARD)}).to(equal({DRAWIO: True, WHITEBOARD: True}))

        with it("should make each edit within 5 seconds"):
            expect({tool: round(seconds, 2) for tool, seconds in self.took.items() if seconds > EDIT_TARGET_SECONDS}).to(be_empty)

    # Issue 288: a batch renamed a step and removed a step before it; each drawing, drawn after the answer, looked for the
    # renamed step at the number it had before the removal, found none, and was told as failing on the scenarios file.
    with context("of a step renamed, with a step before it removed, in one batch"):
        with before.all:
            shop = Shop()
            edits = [
                {"tool": "step.rename", "arguments": {"file": SCENARIOS, "read_path": f"{ONE_BOOK}/step-3", "name": "the Cart total is 6"}},
                {"tool": "step.remove", "arguments": {"file": SCENARIOS, "read_path": f"{ONE_BOOK}/step-1"}},
            ]
            self.answered = shop.answer("graph.batch", edits=edits)
            log = shop.graph.changes
            self.failed = {drawing: log.failure_of(drawing) for drawing in DRAWINGS if log.failure_of(drawing)}
            self.waiting = {written.key: [change.position for change in log.waiting_for(written)] for written in shop.graph.active_fidelity_formats if log.waiting_for(written)}
            self.scenarios = shop.text(SCENARIOS)

        with it("should write both edits in the scenarios"):
            expect(("the Cart total is 6" in self.scenarios, "has an empty Cart" in self.scenarios.split("#### Scenario: Add one book")[1].split("####")[0])).to(equal((True, False)))

        with it("should tell no drawing as failing, since no drawing holds a step"):
            expect(self.failed).to(equal({}))

        with it("should leave no format waiting on either edit"):
            expect(self.waiting).to(equal({}))
