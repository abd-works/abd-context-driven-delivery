"""The first scenario of a story no scenarios file holds, added through the story map: it starts the story's own
scenarios file as the scenarios template heads one, and later scenarios added through the story map reach that file,
each node read from it at the story map's path (card a5840c73b538). The first file was written with no front matter,
and its scenario, with no step yet, read by itself as a story map of headings, so the second was refused."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, BoardsProject  # noqa: E402
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap  # noqa: E402
from harness.agent_tools.tool_call import ToolCall  # noqa: E402

SUB_EPIC = "show-boards/open-boards"
STORY = f"{SUB_EPIC}/share-any-board"
OWN_FILE = "story_tests/show-boards/open-boards/share-any-board/share_any_board_story.test.md"
SUB_EPIC_FILE = "story_tests/show-boards/open-boards/open_boards_story.test.md"
FRONT_MATTER = "---\nfidelity: [specification]\nartifact: [story-scenarios]\nformat: md\nsection: body\n---\n"
BEFORE_ITS_STEPS = f"{FRONT_MATTER}\n## Story: Share Any Board\n\n### Behaviors\n\n#### Scenario: Share a board\n"


def paths_read_from(project: BoardsProject, file: str) -> list[str]:
    """The path of each scenario and step the knowledge graph read from file."""
    graph = ToolCall({}, project.root).session.graph.practices.named("stories").reading.in_graph
    return sorted(node.path for kind in ("Scenario", "When") for node in graph.nodes(kind) if node.source is not None and node.source.file == file)


with description("a story no scenarios file holds, given scenarios through the story map") as self:
    with before.all:
        self.project = story_given_its_first_scenario()
        self.first = self.project.text_of(OWN_FILE)
        self.project.call_from_chat("story.new_scenario", file=MAP_FILE, read_path=STORY, name="Unshare a board")
        self.project.call_from_chat("scenario.new_step", file=OWN_FILE, read_path=f"{STORY}/share-a-board", step_type="when", text="the Person shares the board")

    with it("should start the story's own scenarios file with the scenarios template's front matter, then the story's heading"):
        expect(self.first).to(equal(BEFORE_ITS_STEPS))

    with it("should write a second scenario added through the story map in that file"):
        expect(self.project.text_of(OWN_FILE)).to(contain("#### Scenario: Share a board\n\n*When* the Person shares the board\n\n#### Scenario: Unshare a board\n"))

    with it("should read each scenario and step of that file at the story map's path"):
        expect(paths_read_from(self.project, OWN_FILE)).to(equal([f"{STORY}/share-a-board", f"{STORY}/share-a-board/step-1", f"{STORY}/unshare-a-board"]))

    # Card decd803e8553: the story's heading stayed plain until a write of the whole map, breaking the rule that a story
    # map links each story to its scenarios file (stories.md, story-map-links-to-markdown).
    with it("should link the story's heading on the story map to the new scenarios file, every other line as it was"):
        expect(self.project.text_of(MAP_FILE)).to(equal(f"{FILES[MAP_FILE]}### (S) Person --> [Share Any Board](../{OWN_FILE})\n"))

def story_given_its_first_scenario() -> BoardsProject:
    """The boards project with the story Share Any Board added on the story map and given its first scenario there."""
    project = BoardsProject({MAP_FILE: FILES[MAP_FILE]}, shown_first=MAP_FILE)
    project.call_from_chat("epic.new_story", file=MAP_FILE, read_path=SUB_EPIC, name="Share Any Board", actor="Person")
    project.call_from_chat("story.new_scenario", file=MAP_FILE, read_path=STORY, name="Share a board")
    return project


# Card decd803e8553: the link the first scenario writes on the story map follows the scenarios file where it goes.
with description("a story whose heading on the story map leads to its first scenarios file") as self:
    with context("that is moved under another sub-epic"):
        with before.all:
            self.project = story_given_its_first_scenario()
            self.project.call_from_chat("epic.new_epic", file=MAP_FILE, read_path="show-boards", name="Close Boards")
            self.project.call_from_chat("story.move_under", file=MAP_FILE, read_path=STORY, parent="show-boards/close-boards")

        with it("should lead the heading to the scenarios file in the story's new folder"):
            expect(self.project.text_of(MAP_FILE)).to(contain("--> [Share Any Board](../story_tests/show-boards/close-boards/share-any-board/share_any_board_story.test.md)\n"))

    with context("whose scenarios are moved into its sub-epic's scenarios file, its own file taken away"):
        with before.all:
            self.project = story_given_its_first_scenario()
            self.project.call_from_chat("story.move_scenarios_to", file=MAP_FILE, read_path=STORY, into=SUB_EPIC_FILE)

        with it("should lead the heading to the sub-epic's scenarios file"):
            expect(self.project.text_of(MAP_FILE)).to(contain(f"--> [Share Any Board](../{SUB_EPIC_FILE})\n"))

with description("a scenarios file whose scenarios have no steps yet, read by itself") as self:
    with it("should be read as the story's scenarios"):
        read = MarkdownStoryMap().parse(BEFORE_ITS_STEPS, OWN_FILE)
        expect([scenario.name for story in read.descendants.stories() for scenario in story.scenarios]).to(equal(["Share a board"]))
