"""The file of a story the graph has not read is looked for once something reads the link to it, never as the story map is
made: an edit of one story looked for the files of 740 others of this repository twice, two seconds of each edit."""

from unittest.mock import patch

from expects import equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import MAP, OTHER_STORY, PAYING, SCENARIOS, Shop
from cdd_guidance.practices.stories.model.opened_story_map import OpenedStoryMap
from cdd_guidance.practices.stories.model.story_files_not_read import StoryFilesNotRead
from harness.agent_tools.tool_call import ToolCall
from space.session.spec_support.spec_folders import SPEC_FOLDERS

with description("the stories of a map whose files the graph has not read") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.shop = Shop()
        with patch.object(StoryFilesNotRead, "link_of", autospec=True, side_effect=StoryFilesNotRead.link_of) as looked:
            self.shop.call("story.edit_description", file=MAP, read_path=PAYING, description="The Customer pays.")
            self.looked_in_edit = looked.call_count
        shown = OpenedStoryMap(self.shop.root / MAP, ToolCall({}, self.shop.root).session).shown()
        self.link = shown.part_with(OTHER_STORY).node_links.file

    with after.all:
        self.made.remove()

    with it("should have none of their files looked for by an edit of another story"):
        expect(self.looked_in_edit).to(equal(0))

    with it("should link to the heading of the story in its scenarios file when asked"):
        expect((self.link.path.relative_to(self.shop.root.resolve()).as_posix(), self.link.anchor)).to(equal((SCENARIOS, "story-change-quantity")))
