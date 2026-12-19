"""A story map node given a name a node beside it already has, by a rename or an addition: refused before any line is
written, naming the node already there, so a file never holds two nodes at one path. The person, 2026-12-16, on two
increments of one name in the thin slice: "Don't allow it in the first place" (card 967f33d57d1f)."""

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, SCENARIOS_FILE, BoardsProject
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import OPEN_PROJECTS

THIN_SLICE = ".context/thin-slice.md"
STORY = "show-boards/open-boards/open-any-board"
# Stories a scenarios file holds that the story map does not, as 55 stories of this repository's scenarios files are: each
# is placed under the sub-epic its file's folders name, so its path is under that sub-epic (issue 296).
UNMAPPED = "\n## Story: Pin Board\n\n#### Scenario: Pin a board\n\n*When* the Person pins the board\n" \
    "\n## Story: Star Board\n\n#### Scenario: Star a board\n\n*When* the Person stars the board\n"
# Two increments, a story beside the sub-epic Open Boards, a second epic holding a sub-epic of that story's name, List Boards, a second scenario of Open Any Board beside Open a board, and two
# stories the map does not hold.
SLICED = {
    **FILES,
    MAP_FILE: f"{FILES[MAP_FILE]}## (S) Person --> List Boards\n# (E) Keep Boards\n## (E) List Boards\n### (S) Person --> Keep A Board\n",
    THIN_SLICE: (
        "# Thin slicing\n\n## Increments\n\n### Increment 1: Walking Skeleton\n\n**Stories in this increment:**\n\n- *Open Any Board*\n\n"
        "### Increment 2: Later\n\n**Stories in this increment:**\n\n"
    ),
    SCENARIOS_FILE: f"{FILES[SCENARIOS_FILE]}\n#### Scenario: Shut a board\n\n*When* the Person shuts the board\n{UNMAPPED}",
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

    with context("that is a story renamed to the name of a sub-epic beside it, a node of another kind"):
        with before.all:
            self.refused = _refusal(self.project, "story.rename", file=MAP_FILE, read_path="show-boards/list-boards", name="Open Boards")

        with it("should be refused, naming the sub-epic already there"):
            expect(self.refused).to(contain("already holds show-boards/open-boards"))

    with context("that is a story the story map does not hold, renamed to the name of another such story"):
        with before.all:
            self.refused = _refusal(self.project, "story.rename", file=SCENARIOS_FILE, read_path="show-boards/open-boards/star-board", name="Pin Board")

        with it("should be refused, naming the story already there"):
            expect(self.refused).to(contain("already holds show-boards/open-boards/pin-board"))

    with context("that is a sub-epic moved under an epic holding a story of its name"):
        with before.all:
            self.refused = _refusal(self.project, "epic.move_under", file=MAP_FILE, read_path="keep-boards/list-boards", parent="show-boards")

        with it("should be refused, naming the story already there"):
            expect(self.refused).to(contain("already holds show-boards/list-boards"))

    with context("once every such edit is refused"):
        with it("should leave every file as it was"):
            expect(self.project.sources).to(equal(self.before))


with description("a story map node given a name only it has at its place"):
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.project = BoardsProject(SLICED)

    with after.all:
        OPEN_PROJECTS.close_all()
        self.made.remove()

    with context("that is its own name"):
        with before.all:
            self.refused = _refusal(self.project, "scenario.rename", file=SCENARIOS_FILE, read_path=f"{STORY}/shut-a-board", name="Shut a board")

        with it("should be taken"):
            expect(self.refused).to(be_empty)

    with context("that differs from its own name only in its letters' case"):
        with before.all:
            self.refused = _refusal(self.project, "scenario.rename", file=SCENARIOS_FILE, read_path=f"{STORY}/shut-a-board", name="Shut A Board")

        with it("should be taken"):
            expect(self.refused).to(be_empty)

        with it("should write the new name in the scenarios file"):
            expect(self.project.text_of(SCENARIOS_FILE)).to(contain("#### Scenario: Shut A Board\n"))
