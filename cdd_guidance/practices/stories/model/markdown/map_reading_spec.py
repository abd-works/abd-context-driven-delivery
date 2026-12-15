"""An outline story map read line by line: one epic or story read from the lines its heading writes, as a node's own
lines are read when an edit renders it, and a sub-epic's estimate written after its stories, which estimates the
sub-epic and is kept by no story's lines."""

from expects import be_false, be_none, be_true, equal, expect
from mamba import context, description, it

from cdd_guidance.practices.stories.model.markdown.map_reading import read_map, read_node
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.model.story_map import Epic, Story


with description("one epic or story an outline story map's lines write, read alone"):
    with context("from a story's heading and the description under it"):
        with it("should be the story the heading names, with its actor"):
            read = read_node(MarkdownStoryMap(), ["### (S) Person --> Open Board", "", "The board opens.", ""])
            expect((isinstance(read, Story), read.name, read.actors)).to(equal((True, "Open Board", ["Person"])))

        with it("should hold the lines under the heading as its description"):
            read = read_node(MarkdownStoryMap(), ["### (S) Person --> Open Board", "", "The board opens.", ""])
            expect(read.description_text).to(equal("The board opens."))

    with context("from an epic's heading and the estimate under it"):
        with it("should be the epic, its estimate read"):
            read = read_node(MarkdownStoryMap(), ["# (E) Move Work On Board", "", "* approx 3 increments", ""])
            expect((isinstance(read, Epic), read.name, read.estimate)).to(equal((True, "Move Work On Board", "approx 3 increments")))

        with it("should say its estimate is written under its heading"):
            read = read_node(MarkdownStoryMap(), ["# (E) Move Work On Board", "", "* approx 3 increments", ""])
            expect(read.outline.estimate_at).not_to(be_none)

    with context("from lines whose first line heads nothing"):
        with it("should read none"):
            expect(read_node(MarkdownStoryMap(), ["The board opens.", "", "### (S) Person --> Open Board"])).to(be_none)


with description("a sub-epic of an outline story map whose estimate is written after its stories"):
    with context("read with the whole map"):
        with it("should estimate the sub-epic"):
            read = read_map(MarkdownStoryMap(), _SUB_EPIC_ESTIMATED_AFTER_STORIES.splitlines(), "story-map.md")
            expect(read.epics[0].epics[0].estimate).to(equal("approx 2 increments"))

        with it("should not say the estimate is written under the sub-epic's heading"):
            read = read_map(MarkdownStoryMap(), _SUB_EPIC_ESTIMATED_AFTER_STORIES.splitlines(), "story-map.md")
            expect(read.epics[0].epics[0].outline.estimate_at).to(be_none)

        with it("should keep the estimate line out of the last story's description"):
            read = read_map(MarkdownStoryMap(), _SUB_EPIC_ESTIMATED_AFTER_STORIES.splitlines(), "story-map.md")
            expect(read.epics[0].epics[0].stories[-1].description_text).to(equal(""))


_SUB_EPIC_ESTIMATED_AFTER_STORIES = (
    "# (E) Move Work On Board\n"
    "\n"
    "## (E) Display Board\n"
    "\n"
    "### (S) Person --> Open Board\n"
    "\n"
    "### (S) Person --> Close Board\n"
    "\n"
    "* approx 2 increments\n"
)
