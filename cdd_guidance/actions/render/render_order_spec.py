"""A render drawn in a worker process is handed, in its order, the model the server drew from the knowledge graph, with
each part's links, so the worker only lays out and draws and never opens a graph; a render the graph held no node for
crosses with no model and is drawn from the text it read."""

from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.actions.render.render_order import RenderOrder
from cdd_guidance.practices.stories.model.node_links import LinkTarget, NodeLinks
from cdd_guidance.practices.stories.model.story_map import Epic, Story, StoryMap
from cdd_guidance.practices.stories.stories import Stories
from harness.guidance.practice_formats import RenderRequest
from harness.markdown.format import Format

_MAP_TEXT = "# (E) Check Out\n## (S) Shopper --> Pay For Order\n"


def _drawn_map() -> StoryMap:
    """A story map as the server draws it from the graph: its story carrying the links its node gave it."""
    story_map, epic, story = StoryMap(), Epic("Check Out", 1), Story("Pay For Order", 1)
    story.actors = ["Shopper"]
    story.node_links = NodeLinks(LinkTarget(Path("/shop/story-map.md"), "s-shopper----pay-for-order", 2), LinkTarget(Path("/shop/pay_story.test.md")))
    epic.stories.append(story)
    story_map.epics.append(epic)
    return story_map


def _crossed(request: RenderRequest) -> RenderRequest:
    """request as the worker reads it back from the order the server writes."""
    return RenderOrder.from_text(RenderOrder.from_request(request).text).request_at(request.fidelity)


with description("a render order a worker process draws") as self:
    with before.all:
        self.fidelity = Stories(fidelity="story_map").fidelities.current

    with context("for a story map the server drew from the knowledge graph"):
        with before.all:
            request = RenderRequest(Format("drawio"), _MAP_TEXT, Format("markdown"), fidelity=self.fidelity, drawn=_drawn_map())
            self.crossed = _crossed(request)

        with it("should hand the worker the map the server drew"):
            expect([story.name for story in self.crossed.drawn.descendants.stories()]).to(equal(["Pay For Order"]))

        with it("should hand the worker each part's links"):
            expect(self.crossed.drawn.descendants.stories()[0].node_links).to(equal(_drawn_map().descendants.stories()[0].node_links))

        with it("should still hand the worker the text it read, which the drawing keeps"):
            expect(self.crossed.content).to(equal(_MAP_TEXT))

    with context("for text the knowledge graph holds no node of"):
        with it("should hand the worker no drawn model"):
            request = RenderRequest(Format("drawio"), _MAP_TEXT, Format("markdown"), fidelity=self.fidelity)
            expect(_crossed(request).drawn).to(equal(None))
