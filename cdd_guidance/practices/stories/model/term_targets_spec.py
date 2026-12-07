"""Mamba spec: the link target of each domain term a story's notes link (*term targets*), read with the story by each
format that reads its notes and kept on its node in the knowledge graph, so the scenarios file written from the story
links each underlined term a step names from what the story was read with, never by reading its notes again."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.graph_story_map import GraphStoryMap
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStory, MarkdownStoryMap
from cdd_guidance.practices.stories.model.python.python_story_map import PythonStoryMap
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.rule_fixture import RuleFixture

_TARGET = "../../.context/domain-model.md#cart-aggregate-root-entity"

_SCENARIOS = f"""## Story: Add Book To Cart <!-- id:st-jq0q14 -->

### Domain terms

- ++[Cart]({_TARGET})++ — what the Customer buys from

### Behaviors

#### Scenario: Add a first book <!-- id:sc-u1zqg0 -->

*Given* the Customer has ++Cart++ ++empty cart++
"""

_STORY_MAP = """# (E) Fill Cart <!-- id:ep-rfw03d -->
## (E) Add Books <!-- id:ep-r7i8px -->
### (S) Customer --> Add Book To Cart <!-- id:st-jq0q14 -->
"""


with description("the domain term targets of a story") as self:
    with context("read from its markdown scenarios file"):
        with before.all:
            self.story = MarkdownStoryMap().parse(_SCENARIOS).descendants.stories()[0]

        with it("should hold the target each term its notes link names"):
            expect(self.story.term_targets).to(equal({"Cart": _TARGET}))

    with context("read back from a story test in Python"):
        with before.all:
            files = PythonStoryMap(tests_root="tests").render(MarkdownStoryMap().parse(_SCENARIOS))
            self.story = PythonStoryMap(tests_root="tests").parse(files).descendants.stories()[0]

        with it("should hold the target each term its notes link names"):
            expect(self.story.term_targets).to(equal({"Cart": _TARGET}))

    with context("drawn from the knowledge graph"):
        with before.all:
            fixture = RuleFixture(Stories, {
                "story-map.md": _STORY_MAP,
                "story_tests/fill-cart/add-books/add_book_to_cart_story.test.md": _SCENARIOS,
            })
            drawn = GraphStoryMap(fixture.practice.reading.story_tree, [fixture.root / "story-map.md"], fixture.root).story_map()
            self.story = drawn.descendants.stories()[0]

        with it("should hold the targets its node keeps"):
            expect(self.story.term_targets).to(equal({"Cart": _TARGET}))

    with context("written to its scenarios file"):
        with it("should link each underlined term a step names to its target"):
            story = MarkdownStory.copy_of(MarkdownStoryMap().parse(_SCENARIOS).descendants.stories()[0])
            expect(f"*Given* the Customer has ++[Cart]({_TARGET})++ ++empty cart++" in story.scenarios_text()).to(equal(True))

        with it("should leave a term no target names underlined only"):
            story = MarkdownStory.copy_of(MarkdownStoryMap().parse(_SCENARIOS).descendants.stories()[0])
            story.term_targets = {}
            expect("*Given* the Customer has ++Cart++ ++empty cart++" in story.scenarios_text()).to(equal(True))
