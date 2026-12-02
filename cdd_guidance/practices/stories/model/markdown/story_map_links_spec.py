"""Mamba spec for the links a rendered story map gives each epic and story, in every layout a project keeps its
scenarios in. Every link comes from the knowledge graph: the story map drawn is the one the graph's Stories nodes hold
(*GraphStoryMap*), each part carrying the places its node gives it, a story's own scenarios file or the heading that
names it in a file holding others, else its story test in code; a map read from its file, which no node made, draws no
link at all."""


from expects import contain, equal, expect
from mamba import before, description, it

from cdd_guidance.practices.stories.model.drawio.nodes import DrawIOStoryMap
from cdd_guidance.practices.stories.model.fixtures.scenario_layouts import (
    MAP,
    MAP_TEXT,
    ONE_STORY_PER_FILE,
    PYTHON_ONLY,
    SUB_EPIC_FILE_HOLDING_BOTH,
    TYPESCRIPT_ONLY,
)
from cdd_guidance.practices.stories.model.graph_story_map import GraphStoryMap
from cdd_guidance.practices.stories.model.markdown.links import StoryMapLinks
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.rule_fixture import RuleFixture
from harness.guidance.practice_formats import Written


class _Project:
    """A project written in one layout, read into a knowledge graph, its story map drawn from the graph's nodes into the
    folder the story map sits in."""

    def __init__(self, files: dict[str, str]) -> None:
        self._fixture = RuleFixture(Stories, {MAP: MAP_TEXT, **files})
        self.root = self._fixture.root
        self.folder = (self.root / MAP).parent
        tree = self._fixture.practice.reading.story_tree
        self.story_map = GraphStoryMap(tree, [self.root / MAP], self.root).story_map()
        self.links = StoryMapLinks(self.folder)

    def story(self, name: str):
        return next(story for story in self.story_map.descendants.stories() if story.name == name)

    def link_of(self, name: str) -> str:
        return self.links.story_file(self.story(name))

    def drawn(self) -> str:
        return DrawIOStoryMap().render(self.story_map, Written(folder=self.folder))


with description("the links a story map drawn from the knowledge graph gives each epic and story") as self:
    with before.all:
        self.layouts = {
            "one story per file": _Project(ONE_STORY_PER_FILE),
            "a sub-epic file": _Project(SUB_EPIC_FILE_HOLDING_BOTH),
            "Python alone": _Project(PYTHON_ONLY),
            "a TypeScript shared story file": _Project(TYPESCRIPT_ONLY),
        }

    with it("should link a story to its own scenarios file"):
        expect(self.layouts["one story per file"].link_of("Pay For Order")).to(equal("../story_tests/check-out/pay/pay-for-order/pay_for_order_story.test.md"))

    with it("should link each story a sub-epic's markdown file holds to its heading there"):
        expect([self.layouts["a sub-epic file"].link_of(name) for name in ("Pay For Order", "Cancel Order")]).to(equal([
            "../story_tests/check-out/pay/pay_story.test.md#story-pay-for-order",
            "../story_tests/check-out/pay/pay_story.test.md#story-cancel-order",
        ]))

    with it("should link each story a story test in Python holds to that story test"):
        expect(self.layouts["Python alone"].link_of("Cancel Order")).to(equal("../story_tests/check-out/pay/pay_story.test.py"))

    with it("should link each story a shared story file in TypeScript holds to that file"):
        expect(self.layouts["a TypeScript shared story file"].link_of("Cancel Order")).to(equal("../story_tests/check-out/pay/pay.story.shared.ts"))

    with it("should link a story to its entry in the story map its node was read from"):
        project = self.layouts["one story per file"]
        expect(project.links.entry_for(project.story("Cancel Order"))).to(equal("story-map.md#s-shopper----cancel-order"))

    with it("should link a sub-epic to its entry in the story map"):
        project = self.layouts["one story per file"]
        expect(project.links.entry_for(project.story_map.epics[0].epics[0])).to(equal("story-map.md#e-pay"))

    with it("should draw a story a sub-epic's markdown file holds linked to its heading there"):
        expect(self.layouts["a sub-epic file"].drawn()).to(contain('link="../story_tests/check-out/pay/pay_story.test.md#story-cancel-order"'))

    with it("should open a story's heading in a file holding others at that heading's line in the draw.io editor of VS Code and Cursor"):
        expect(self.layouts["a sub-epic file"].drawn()).to(contain('hedietLinkedDataV1_start_line_x-num="10"'))

    with it("should draw no link for a story map read from its file, which no node of the graph made"):
        project = self.layouts["one story per file"]
        drawn = DrawIOStoryMap().render(MarkdownStoryMap().parse(MAP_TEXT), Written(folder=project.folder))
        expect("link=" in drawn).to(equal(False))
