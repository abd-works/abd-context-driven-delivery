"""A render drawn in a worker process is handed, in its order, the model the server drew from the knowledge graph, with
each part's links, so the worker only lays out and draws and never opens a graph; a render the graph held no node for
crosses with no model and is drawn from the text it read."""

from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.actions.render.render_order import RenderOrder
from cdd_guidance.practices.stories.model.node_links import NodeLinks
from harness.guidance.link_target import LinkTarget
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


_SHOP_DOCUMENT = ".context/shop-model.md"
_SHOP_MODEL = """# Shop model

## sales

### Order <<Aggregate Root>>

------
+ number: str

### OrderLine <<Entity>>

------
+ quantity: int
"""
_ORDER_CODE = '''class Order:
    """An order a customer places."""

    def add_line(self, product: str) -> None:
        self.product = product
'''


def _places(model) -> list:
    return [(oclass.name, oclass.node_place) for oclass in model.every_class()]


with description("a render order for a class diagram the server drew from the knowledge graph") as self:
    with before.all:
        from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

        self.fidelity = CleanEngineering(fidelity="model").fidelities.current

    with context("of a model document"):
        with before.all:
            from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
            from cdd_guidance.practices.clean_engineering.reading.graph_class_model import GraphClassModel
            from harness.graph.rule_fixture import RuleFixture

            fixture = RuleFixture(CleanEngineering, {_SHOP_DOCUMENT: _SHOP_MODEL})
            self.drawn = GraphClassModel(fixture.practice.reading).drawn([fixture.root / _SHOP_DOCUMENT])
            self.crossed = _crossed(RenderRequest(Format("drawio"), _SHOP_MODEL, Format("markdown"), fidelity=self.fidelity, drawn=self.drawn))

        with it("should hand the worker the document read as the graph's reading reads it, each class at its node's place"):
            expect(_places(self.crossed.drawn)).to(equal(_places(self.drawn)))

    with context("of code"):
        with before.all:
            from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
            from cdd_guidance.practices.clean_engineering.reading.graph_class_model import GraphClassModel
            from harness.graph.rule_fixture import RuleFixture

            fixture = RuleFixture(CleanEngineering, {"shop/order.py": _ORDER_CODE})
            self.drawn = GraphClassModel(fixture.practice.reading).drawn([fixture.root / "shop/order.py"])
            self.crossed = _crossed(RenderRequest(Format("drawio"), _ORDER_CODE, Format("python"), fidelity=self.fidelity, drawn=self.drawn))

        with it("should hand the worker the classes the code's nodes hold, each at its node's place"):
            expect(_places(self.crossed.drawn)).to(equal(_places(self.drawn)))


with description("a render order for a modules view the server drew from the knowledge graph") as self:
    with it("should hand the worker the module cards read as the server read them, each module at its folder node's place"):
        from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
        from cdd_guidance.practices.clean_engineering.reading.graph_class_model import GraphClassModel
        from harness.graph.rule_fixture import RuleFixture

        card = "# shop\n\n- **Purpose:** take orders\n- **Seam (terms):** Order\n- **Dependencies (one-way):** none\n"
        fixture = RuleFixture(CleanEngineering, {"shop/.context/module-context.md": card, "shop/order.py": _ORDER_CODE})
        drawn = GraphClassModel(fixture.practice.reading).drawn([fixture.root / "shop/.context/module-context.md"])
        fidelity = CleanEngineering(fidelity="model").fidelities.current
        crossed = _crossed(RenderRequest(Format("drawio"), card, Format("markdown"), fidelity=fidelity, drawn=drawn))
        expect([(module.name, module.node_place) for module in crossed.drawn.modules]).to(equal([(module.name, module.node_place) for module in drawn.modules]))


with description("a render order for a domain model the server drew from the knowledge graph") as self:
    with before.all:
        from cdd_guidance.practices.ddd.ddd import Ddd
        from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap
        from harness.graph.rule_fixture import RuleFixture

        model = (Path(__file__).resolve().parents[2] / "practices" / "ddd" / "model" / "_examples" / "expected" / "domain-model.md").read_text(encoding="utf-8")
        fixture = RuleFixture(Ddd, {".context/domain-model.md": model})
        self.drawn = GraphDomainMap(fixture.practice.reading).drawn([fixture.root / ".context/domain-model.md"])
        fidelity = Ddd(fidelity="model").fidelities.current
        self.crossed = _crossed(RenderRequest(Format("drawio"), model, Format("markdown"), fidelity=fidelity, drawn=self.drawn))

    with it("should hand the worker the document read as the DDD reading reads it, each class card at its building block's place"):
        cards = lambda drawn: [(oclass.name, oclass.node_place) for aggregate in drawn.every_aggregate for oclass in aggregate.classes]
        expect(cards(self.crossed.drawn)).to(equal(cards(self.drawn)))


with description("a render order written over a UX map file the knowledge graph read") as self:
    with before.all:
        from cdd_guidance.practices.ux.model.nodes import Control, Region, Screen
        from cdd_guidance.practices.ux.model.ux_map import UxMap
        from cdd_guidance.practices.ux.ux import Ux

        held = UxMap.create("Bookshop")
        details = Screen("Book Details", 0)
        region = Region("Add To Cart", 0)
        quantity = Control("Quantity", 0)
        quantity.show_story("[View Book](story_tests/shop/view_book_story.test.md#story-view-book)")
        region.append_control(quantity)
        details.append_region(region)
        held.append_screen(details)
        fidelity = Ux(fidelity="ia").fidelities.current
        self.crossed = _crossed(RenderRequest(Format("drawio"), "", Format("markdown"), fidelity=fidelity, held=held))

    with it("should hand the worker the map the graph holds of the file, with what each control serves"):
        quantity = self.crossed.held.find_screen("Book Details").regions[0].controls[0]
        expect(quantity.story_keys).to(equal(["[View Book](story_tests/shop/view_book_story.test.md#story-view-book)"]))
