"""A story map node given a name a node beside it already has, by a rename or an addition: refused before any line is
written, naming the node already there, so a file never holds two nodes at one path. The person, 2026-12-16, on two
increments of one name in the thin slice: "Don't allow it in the first place" (card 967f33d57d1f)."""

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, SCENARIOS_FILE, BoardsProject
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import OPEN_PROJECTS

THIN_SLICE = ".context/thin-slice.md"
STORY = "show-boards/open-boards/open-any-board"
# Two increments, and a second scenario of Open Any Board beside Open a board.
SLICED = {
    **FILES,
    THIN_SLICE: (
        "# Thin slicing\n\n## Increments\n\n### Increment 1: Walking Skeleton\n\n**Stories in this increment:**\n\n- *Open Any Board*\n\n"
        "### Increment 2: Later\n\n**Stories in this increment:**\n\n"
    ),
    SCENARIOS_FILE: f"{FILES[SCENARIOS_FILE]}\n#### Scenario: Shut a board\n\n*When* the Person shuts the board\n",
}


def _refusal(project: BoardsProject, tool: str, **arguments: str) -> str:
    """What the refusal of tool, called as a chat calls it, says; empty when the edit was taken."""
    try:
        project.call_from_chat(tool, **arguments)
    except Exception as refused:  # noqa: BLE001 - the examples read what the refusal says
        return str(refused)
    return ""


with description("a story map node given a name a node beside it already has") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.project = BoardsProject(SLICED, toolsets=("cdd_guidance.practices.stories.model.story_map:Increment",))
        self.before = self.project.sources

    with after.all:
        OPEN_PROJECTS.close_all()
        self.made.remove()

    with context("that is an increment renamed to another increment's name"):
        with before.all:
            self.refused = _refusal(self.project, "increment.rename", file=MAP_FILE, read_path="increments/later", name="Walking Skeleton")

        with it("should be refused, naming the increment already there"):
            expect(self.refused).to(contain("already holds increments/walking-skeleton"))

    with context("that is a new increment of another increment's name"):
        with before.all:
            self.refused = _refusal(self.project, "story-map.new_increment", file=MAP_FILE, name="Later")

        with it("should be refused, naming the increment already there"):
            expect(self.refused).to(contain("already holds an increment called Later"))

    with context("that is a scenario renamed to the name of another scenario of its story"):
        with before.all:
            self.refused = _refusal(self.project, "scenario.rename", file=SCENARIOS_FILE, read_path=f"{STORY}/shut-a-board", name="Open a board")

        with it("should be refused, naming the scenario already there"):
            expect(self.refused).to(contain(f"already holds {STORY}/open-a-board"))

    with context("that is a new scenario of the name a scenario of its story has"):
        with before.all:
            self.refused = _refusal(self.project, "story.new_scenario", file=SCENARIOS_FILE, read_path=STORY, name="Open a board")

        with it("should be refused, naming the scenario already there"):
            expect(self.refused).to(contain("Open Any Board already holds a scenario called Open a board"))

    with context("once every such edit is refused"):
        with it("should leave every file as it was"):
            expect(self.project.sources).to(equal(self.before))
