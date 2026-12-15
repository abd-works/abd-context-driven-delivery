"""Mamba spec: a story map written to story-graph.json reads back as the same map."""

from pathlib import Path

from expects import equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.round_trip_story_map import outline, round_trip_story_map
from cdd_guidance.practices.stories.model.json.nodes import JsonParseError, JsonStoryMap
from cdd_guidance.practices.stories.model.node_links import NodeLinks
from harness.guidance.link_target import LinkTarget
from cdd_guidance.practices.stories.model.story_map_files import StoryMapFiles
from cdd_guidance.practices.stories.model.story_map import StoryMap
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with description("a story map saved as story-graph.json") as self:
    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()
        self.story_map = round_trip_story_map()
        self.story_map.examples["open account"] = {"balance": "120"}
        self.story_map.epics[0].examples["due bill"] = {"amount": "40"}
        self.read = JsonStoryMap().parse(JsonStoryMap().render(self.story_map))

    with it("should read back every epic, story, kind, actor, background step, and scenario step"):
        expect(outline(self.read)).to(equal(outline(self.story_map)))

    with it("should read back the examples an epic shares"):
        expect(self.read.epics[0].examples["due bill"].cells()).to(equal({"amount": "40"}))

    with it("should read back the examples the story map shares"):
        expect(self.read.examples["open account"].cells()).to(equal({"balance": "120"}))

    # A render's worker process is handed the map drawn from the knowledge graph as story-graph.json, so each part's
    # links must cross with it.
    with context("whose epics and stories carry the links their graph nodes gave them"):
        with before.each:
            epic, story = self.story_map.epics[0], self.story_map.epics[0].epics[0].stories[0]
            epic.node_links = NodeLinks(LinkTarget(Path("/shop/story-map.md"), "e-check-out", 3))
            story.node_links = NodeLinks(
                LinkTarget(Path("/shop/story-map.md"), "s-shopper----pay", 5),
                LinkTarget(Path("/shop/story_tests/pay_story.test.py")),
                (("Pay Screen", Path("/shop/ux/pay.dc.html")),),
            )
            self.read = JsonStoryMap().parse(JsonStoryMap().render(self.story_map))

        with it("should read back an epic's link to its story map entry"):
            expect(self.read.epics[0].node_links).to(equal(self.story_map.epics[0].node_links))

        with it("should read back a story's links to its entry, its own file and its screens"):
            expect(self.read.epics[0].epics[0].stories[0].node_links).to(equal(self.story_map.epics[0].epics[0].stories[0].node_links))

        with it("should read back no links on a part that carried none"):
            expect(self.read.epics[0].epics[0].node_links).to(equal(NodeLinks()))

    with context("that is corrupt on disk"):
        with before.each:
            self.made = SPEC_FOLDERS.since()
            self.folder = Path(SPEC_FOLDERS.made())
            (self.folder / "story-graph.json").write_text("{not json", encoding="utf-8")

        with after.each:
            made = getattr(self, "made", None)
            if made is not None:
                made.remove()

        with it("should fail naming the file rather than read as no story map"):
            expect(lambda: JsonStoryMap().read_file(self.folder / "story-graph.json", self.folder)).to(raise_error(JsonParseError))

    with context("that a folder does not hold"):
        with it("should read as no story map"):
            expect(StoryMapFiles(Path(SPEC_FOLDERS.made())).story_graph()).to(equal(None))

    with after.each:
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()
