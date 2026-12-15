"""Mamba spec for one project's story canvas rendered in one call (ProjectStoryCanvas): the story map and the UX map
read from the project's roots, the fixtures bundle built, each story's prototype screen written and named on the UX
map, the canvas rendered into the working version with each story's and scenario's place in its scenario file, and the
walk written beside it; and a stop, with nothing rendered, when the fixtures cannot be built."""

import dataclasses
import io
import json
import shutil
from pathlib import Path

from expects import contain, equal, expect, have_key, raise_error, be_false, be_true
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph reads
from cdd_guidance.practices.ux.model.claude_design.canvas_explorer import CanvasExplorer
from cdd_guidance.practices.ux.model.claude_design.project_story_canvas import (
    CLASSES_STILL_READ,
    FixturesNotBuilt,
    ProjectRootNotAbsolute,
    ProjectStoryCanvas,
    ScreenLeftOut,
    ScreenNotOnUxMap,
    UxMapDrawsNoScreen,
    UxMapScopesNothing,
    UxMapNotFound,
    UxMapUnreadable,
)
from cdd_guidance.practices.ux.model.claude_design.screen_files import ScreenFiles
from cdd_guidance.practices.ux.model.claude_design.story_canvas import EXPLORER_CLASSES_STILL_READ
from cdd_guidance.practices.ux.model.claude_design.story_canvas_graph import ScopeLinkReachesNothing, StoryCanvasGraph, StoryMapNotOnGraph
from cdd_guidance.practices.ux.model.claude_design.story_screen import PortedCanvasMarkup, StoryScreen, WrittenMarkup
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from harness.design_canvas.versions import UnshownStepValues
from harness.graph.graph import Graph
from harness.annotations.name import Name
from space.session.spec_support.spec_folders import SPEC_FOLDERS

STORY_MAP = """# (E) Place Order
## (S) Customer --> [Order Plan](../story_tests/place-order/order-plan/order_plan_story.test.md#story-order-plan)
"""

SCENARIOS = """# Story: Order Plan

#### Scenario: Customer orders the Ace plan

*Given* the **Customer** has an empty cart
*When* the **Customer** orders the "Ace" plan
*Then* the order holds the "Ace" plan
"""

RETURN_EPIC = """# (E) Return Order
## (S) Customer --> [Return Item](../story_tests/return-order/return-item/return_item_story.test.md#story-return-item)
"""

THIN_SLICE = """# Thin slicing

## Increments

### Increment 1: First Returns

**Stories in this increment:**

- *Return Item*
"""

RETURN_SCENARIOS = """# Story: Return Item

#### Scenario: Customer returns the Ace plan

*Given* the **Customer** holds the "Ace" plan
*When* the **Customer** returns the "Ace" plan
*Then* the order holds no plan
"""

# The screen's link to Order Plan, a markdown link to the story's path.
ORDER_PLAN = "[Order Plan](#place-order/order-plan)"
_SCENARIOS_FILE = "tests/story_tests/place-order/order-plan/order_plan_story.test.md"

UX_MAP = {"name": "Shop screens", "scope": "[Place Order](#place-order)", "screens": [
    {"name": "order-plan", "slug": "order-plan", "story_keys": [ORDER_PLAN], "image": "", "prototype": "",
     "domain_terms": ["Order.plan"]}]}


def write(root: Path, path: str, text: str) -> None:
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text(text, encoding="utf-8")


class RecordedFixtures:
    """A fixtures builder that writes a bundle and keeps the stories it was asked for."""

    def __init__(self) -> None:
        self.stories = []

    def check(self):
        pass

    def build(self, story_names, out_file):
        self.stories = list(story_names)
        Path(out_file).parent.mkdir(parents=True, exist_ok=True)
        Path(out_file).write_text("window.CanvasFixtures = {};\n", encoding="utf-8")
        return Path(out_file)


class RefusedFixtures:
    """A fixtures builder whose check passes and whose build fails, as a bundler that stops part way does."""

    def check(self):
        pass

    def build(self, story_names, out_file):
        raise RuntimeError("story-test.ts: no export storyBindings")


class NoMisses:
    misses = []
    differences = []
    warnings = []

    def write(self, path):
        Path(path).write_text("# Walk\n", encoding="utf-8")
        return Path(path)


class QuietWalk:
    """A walk that renders nothing, so the unit tier stays out of Node; the heavy spec walks for real."""

    def __init__(self, version) -> None:
        self.version = version

    def walk(self, story_map, beside=None):
        return NoMisses()


def order_screen() -> StoryScreen:
    return StoryScreen(title="Order Plan", story="Order Plan", markup=WrittenMarkup(head="", body="<main>{{ order.plan }}</main>"),
                       positions={"sc-ordace": [{"page": "plans"}, {"page": "order"}]})


class MinusSignMissed:
    misses = ["Then the cart reads \u2212$5.00"]
    differences = []
    warnings = []

    def write(self, path):
        Path(path).write_text("# Walk\n", encoding="utf-8")
        return Path(path)


class MinusSignWalk(QuietWalk):
    def walk(self, story_map, beside=None):
        return MinusSignMissed()


class StoryNotLoaded(NoMisses):
    warnings = ['Canvas fixtures: story "Order Plan" not loaded Error: Story registry: unknown story "Order Plan"']


class StoryNotLoadedWalk(QuietWalk):
    def walk(self, story_map, beside=None):
        return StoryNotLoaded()


def project_canvas(root: Path, graph: Graph, fixtures) -> ProjectStoryCanvas:
    return ProjectStoryCanvas(project_root=root, ux_root=root / "ux", stories_root=root / "tests" / ".context", graph=graph,
                              fixtures=fixtures, walk_type=QuietWalk)


def graph_of(root: Path) -> Graph:
    """The knowledge graph of the project's story map, scenarios and UX map, as the session's graph reads them."""
    graph = Graph()
    graph.load_working_copy(str(root), {"stories": str(root / "tests"), "ux": str(root / "ux")}, force=True)
    return graph


# A step of the scenario names the class its term links, whose card the canvas opens.
_LINKED_SCENARIOS = SCENARIOS.replace('the order holds the "Ace" plan', 'the ++[order](../../../orders/.context/orders-model.md#order)++ holds the "Ace" plan')
_ORDERS_MODEL = "# orders\n\n## Order\n\nThe order of one customer.\n\n------\n----\n+ hold(plan: str)\n"


# Card 300fb6bcbc31: the session's graph holds the story map alone until a story is opened, and this repository's canvas,
# 113 stories, would have been drawn with none of its 398 scenarios and no class.
with description("a project's story canvas rendered from a graph opened by names, which has read no scenarios file") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="story-canvas-")).resolve()
        write(self.root, ".context/story-map.md", STORY_MAP)
        write(self.root, "story_tests/place-order/order-plan/order_plan_story.test.md", _LINKED_SCENARIOS)
        write(self.root, "orders/.context/orders-model.md", _ORDERS_MODEL)
        write(self.root, "ux/ux.json", json.dumps(UX_MAP, indent=2))
        self.graph = Graph()
        self.graph.reads.open_names(self.root)
        rendered = project_canvas(self.root, self.graph, RecordedFixtures()).render({"order-plan": order_screen()})
        self.project = rendered.version.folder / "project"

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should draw each story in scope with its scenarios"):
        expect([len(scenario.groups) for scenario in CanvasExplorer(self.project).scenarios()]).to(equal([2]))

    with it("should open the class a step's term links"):
        expect((self.project / "graph.js").read_text(encoding="utf-8")).to(contain("The order of one customer."))


with description("a project's story canvas rendered in one call") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="story-canvas-")).resolve()
        write(self.root, "tests/.context/story-map.md", STORY_MAP)
        write(self.root, "tests/story_tests/place-order/order-plan/order_plan_story.test.md", SCENARIOS)
        write(self.root, "ux/ux.json", json.dumps(UX_MAP, indent=2))
        self.graph = graph_of(self.root)

    with before.each:
        shutil.rmtree(self.root / "ux", ignore_errors=True)
        write(self.root, "ux/ux.json", json.dumps(UX_MAP, indent=2))

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("when the fixtures build"):
        with before.each:
            self.fixtures = RecordedFixtures()
            self.rendered = project_canvas(self.root, self.graph, self.fixtures).render({"order-plan": order_screen()})
            self.project = self.rendered.version.folder / "project"

        with it("should draw every screen in the canvas's one theme, named once"):
            canvas = ProjectStoryCanvas(project_root=self.root, ux_root=self.root / "ux", stories_root=self.root / "tests" / ".context",
                                        graph=self.graph, fixtures=RecordedFixtures(), walk_type=QuietWalk, theme="dark")
            project = canvas.render({"order-plan": order_screen()}).version.folder / "project"
            expect((project / "screens" / "order-plan.dc.html").read_text(encoding="utf-8")).to(contain('<div class="canvas-screen" data-theme="dark"'))

        with it("should hand the walk the prototype a production view stands beside, by the screen's slug"):
            handed = {}

            class BesideWalk(QuietWalk):
                def walk(self, story_map, beside=None):
                    handed.update(beside or {})
                    return NoMisses()

            prototype = StoryScreen(title="Order Plan", story="Order Plan", markup=WrittenMarkup(head="", body="<main>prototype</main>"), positions={})
            production = StoryScreen(title="Order Plan", story="Order Plan", markup=WrittenMarkup(head="", body="<main>production</main>"), positions={},
                                     beside=prototype)
            ProjectStoryCanvas(project_root=self.root, ux_root=self.root / "ux", stories_root=self.root / "tests" / ".context",
                               graph=self.graph, fixtures=RecordedFixtures(), walk_type=BesideWalk).render({"order-plan": production})
            expect((list(handed), "<main>prototype</main>" in handed["order-plan"])).to(equal((["order-plan"], True)))

        with it("should say it is ready to publish titled exactly as the canvas and its version are named, ux-mockup.version-1"):
            expect(self.rendered.summary()).to(contain("Ready to publish as a new canvas titled exactly 'ux-mockup.version-1'"))

        with it("should say not to publish it until the person says so in chat"):
            expect(self.rendered.summary()).to(contain("Do not publish it until the person says so in chat"))

        with it("should render into the working version of the UX root's design canvas"):
            expect(self.rendered.version.folder).to(equal(self.root / "ux" / "design-canvas" / "version-1"))
            expect((self.project / "canvas.json").is_file()).to(be_true)

        with it("should build the fixtures bundle for every story on the map, by its path"):
            expect(self.fixtures.stories).to(equal(["place-order/order-plan"]))
            expect((self.project / "fixtures" / "canvas-fixtures.js").is_file()).to(be_true)

        with it("should write each story's prototype screen and name it on the UX map, keeping the map's other fields"):
            expect((self.project / "screens" / "order-plan.dc.html").read_text(encoding="utf-8")).to(contain("{{ order.plan }}"))
            screen = json.loads((self.root / "ux" / "ux.json").read_text(encoding="utf-8"))["screens"][0]
            expect(screen["prototype"]).to(equal("screens/order-plan.dc.html"))
            expect(screen["domain_terms"]).to(equal(["Order.plan"]))

        with it("should list the scenario in the explorer as one step group per action, playing the story's screen"):
            scenario = next(CanvasExplorer(self.project).scenarios())
            expect(scenario.screen).to(equal("order-plan"))
            expect(len(scenario.groups)).to(equal(2))

        with it("should give the explorer each story's and scenario's place in its scenario file"):
            explorer = (self.project / "screens" / "explorer.dc.html").read_text(encoding="utf-8")
            scenario_file = (self.root / "tests/story_tests/place-order/order-plan/order_plan_story.test.md").as_posix()
            expect(explorer.replace("\\\\", "/").replace("\\/", "/")).to(contain(f"{scenario_file}:1"))
            expect(explorer.replace("\\\\", "/").replace("\\/", "/")).to(contain(f"{scenario_file}:3"))

        with it("should write the walk of the screens into the version's folder"):
            expect(self.rendered.walk_file).to(equal(self.rendered.version.folder / "walk.md"))
            expect(self.rendered.walk_file.is_file()).to(be_true)

        with it("should say nothing of stale sources while the files it was drawn from are as it drew them"):
            expect(self.rendered.summary()).not_to(contain("Stale"))

        with context("whose scenarios file changed after the render"):
            with before.each:
                self.scenario_file = self.root / "tests/story_tests/place-order/order-plan/order_plan_story.test.md"
                write(self.root, "tests/story_tests/place-order/order-plan/order_plan_story.test.md", SCENARIOS + "\n")

            with after.each:
                write(self.root, "tests/story_tests/place-order/order-plan/order_plan_story.test.md", SCENARIOS)

            with it("should say first that the version is stale, naming the scenarios file"):
                expect(self.rendered.summary().splitlines()[:2]).to(equal([
                    f"Stale: 1 file(s) this version was drawn from changed after it was rendered at {self.rendered.version.rendered_at}; "
                    "render the canvas again before publishing or reviewing it:",
                    f"  - {self.scenario_file.resolve().as_posix()}",
                ]))

        with context("whose UX map changed after the render"):
            with it("should name the UX map as stale"):
                write(self.root, "ux/ux.json", json.dumps(UX_MAP))
                expect(self.rendered.version.stale_sources()).to(equal([(self.root / "ux" / "ux.json").resolve().as_posix()]))

    with context("when a screen is ported from another canvas that names the files it needs"):
        with before.each:
            write(self.root, "ux/prototype/Main.dc.html", '<head><script src="./vendor/react.js"></script>\n<script src="domain.js"></script></head>')
            write(self.root, "ux/prototype/domain.js", "window.Domain = {};")
            files = ScreenFiles(component=self.root / "ux/prototype/Main.dc.html", needs={"domain.js": self.root / "ux/prototype/domain.js"},
                                dropped=(r"vendor/",))
            ported = StoryScreen(title="Order Plan", story="Order Plan", markup=PortedCanvasMarkup("flow", files=files),
                                 positions={"sc-ordace": [{"page": "plans"}]})
            self.rendered = project_canvas(self.root, self.graph, RecordedFixtures()).render({"order-plan": ported})
            self.project = self.rendered.version.folder / "project"

        with it("should copy the component beside the screens, linking the copies of what it loads"):
            component = (self.project / "screens" / "flow.dc.html").read_text(encoding="utf-8")
            expect(component).to(equal('<head><script src="../domain.js"></script></head>'))

        with it("should copy the files it loads into the version"):
            expect((self.project / "domain.js").is_file()).to(be_true)

    with context("when a ported screen mounts views of its own through dc-import"):
        with before.each:
            write(self.root, "ux/prototype/Flow.dc.html", '<x-dc><dc-import name="PanelView"></dc-import></x-dc>')
            write(self.root, "ux/prototype/flow/PanelView.dc.html", "<x-dc><span>panel</span></x-dc>")
            files = ScreenFiles(component=self.root / "ux/prototype/Flow.dc.html")
            ported = StoryScreen(title="Order Plan", story="Order Plan", markup=PortedCanvasMarkup("Flow", files=files),
                                 positions={"sc-ordace": [{"page": "plans"}]})
            self.rendered = project_canvas(self.root, self.graph, RecordedFixtures()).render({"order-plan": ported})
            self.project = self.rendered.version.folder / "project"

        with it("should copy each view beside the screens"):
            expect((self.project / "screens" / "PanelView.dc.html").read_text(encoding="utf-8")).to(equal("<x-dc><span>panel</span></x-dc>"))

        with it("should record where each view's copy comes from in screen-sources.json"):
            sources = json.loads((self.project / "screen-sources.json").read_text(encoding="utf-8"))
            expect(sources["screens/PanelView.dc.html"]).to(equal({"from": "ux/prototype/flow/PanelView.dc.html", "kind": "copy"}))

        with it("should place each view on the canvas in canvas.json"):
            canvas = json.loads((self.project / "canvas.json").read_text(encoding="utf-8"))
            expect(canvas["boards"]).to(have_key("screens/PanelView.dc.html"))

    # Card 1c5dc90f214d: GuidancePage's act enum was a static list, and each new act had to be added to it by hand.
    with context("when a ported screen declares an enum prop its positions give values"):
        with before.each:
            props = json.dumps({"scenario": {"editor": None}, "act": {"editor": "enum", "options": ["plans"]}})
            write(self.root, "ux/prototype/Flow.dc.html", f"<x-dc></x-dc>\n<script type=\"text/x-dc\" data-dc-script data-props='{props}'></script>")
            files = ScreenFiles(component=self.root / "ux/prototype/Flow.dc.html")
            ported = StoryScreen(title="Order Plan", story="Order Plan", markup=PortedCanvasMarkup("Flow", files=files),
                                 positions={"sc-ordace": [{"act": "plans"}, {"act": "order"}]})
            self.rendered = project_canvas(self.root, self.graph, RecordedFixtures()).render({"order-plan": ported})
            self.project = self.rendered.version.folder / "project"

        with it("should write the enum's options in the component's copy from the values its screens hand it"):
            copied = (self.project / "screens" / "Flow.dc.html").read_text(encoding="utf-8")
            expect(copied).to(contain('"act": {"editor": "enum", "options": ["order", "plans"]}'))

    # Card 57990e958372: each view kept its own copy of the brand's colours, so a change to the tokens file reached none.
    with context("when the UX map names its theme's tokens file and a ported view's script holds a tokens line"):
        with before.each:
            write(self.root, "ux/brand.css", "html[data-theme=\"engineering\"] { --bg: #0B0B0B; --text: #E8E8ED; }")
            write(self.root, "ux/ux.json", json.dumps({**UX_MAP, "theme": "engineering", "theme_tokens": "brand.css"}, indent=2))
            write(self.root, "ux/prototype/Flow.dc.html", '<x-dc><dc-import name="PanelView"></dc-import></x-dc>')
            write(self.root, "ux/prototype/flow/PanelView.dc.html", "<x-dc></x-dc>\n<script>\nconst BRAND = {};\n</script>")
            files = ScreenFiles(component=self.root / "ux/prototype/Flow.dc.html")
            ported = StoryScreen(title="Order Plan", story="Order Plan", markup=PortedCanvasMarkup("Flow", files=files),
                                 positions={"sc-ordace": [{"page": "plans"}]})
            self.project = project_canvas(self.root, self.graph, RecordedFixtures()).render({"order-plan": ported}).version.folder / "project"

        with it("should write the view's copy its tokens line from the theme's tokens file"):
            copied = (self.project / "screens" / "PanelView.dc.html").read_text(encoding="utf-8")
            expect(copied).to(contain('const BRAND = {"bg": "#0B0B0B", "text": "#E8E8ED", "light": {}, "practices": {'))

    # Card d87e3172edec: GuidancePage keyed its step actions by an act name kept by hand, so a story renamed on the map
    # never reached the page.
    with context("when a ported view's script keys step actions by the paths of the Whens the UX map's interactions carry out"):
        with before.each:
            ace = "place-order/order-plan/customer-orders-the-ace-plan"
            pair = {"when": f"[Order Plan › Customer orders the Ace plan › the Customer orders the Ace plan](#{ace}/step-2)",
                    "thens": [f"[Order Plan › Customer orders the Ace plan › the order holds it](#{ace}/step-3)"]}
            screen = {**UX_MAP["screens"][0], "interactions": [{"name": "order Ace", "pair": pair, "state": {"act": "order-ace"}}]}
            write(self.root, "ux/ux.json", json.dumps({**UX_MAP, "screens": [screen]}, indent=2))
            write(self.root, "ux/prototype/Flow.dc.html", '<x-dc><dc-import name="PanelView"></dc-import></x-dc>')
            actions = {f"{ace}/step-2": [["reset"]], "place-order/old-story/gone/step-2": [["reset"]]}
            write(self.root, "ux/prototype/flow/PanelView.dc.html",
                  f"<x-dc></x-dc>\n<script>\nconst STEP_ACTIONS = {json.dumps(actions)};\nconst STEP_PATHS = {{}};\n</script>")
            files = ScreenFiles(component=self.root / "ux/prototype/Flow.dc.html")
            ported = StoryScreen(title="Order Plan", story="Order Plan", markup=PortedCanvasMarkup("Flow", files=files),
                                 positions={"sc-ordace": [{"act": "order-ace"}]})
            self.rendered = project_canvas(self.root, self.graph, RecordedFixtures()).render({"order-plan": ported})

        with it("should write the view's copy the path of the When each act carries out"):
            copied = (self.rendered.version.folder / "project" / "screens" / "PanelView.dc.html").read_text(encoding="utf-8")
            expect(copied).to(contain('const STEP_PATHS = {"order-ace": "place-order/order-plan/customer-orders-the-ace-plan/step-2"};'))

        with it("should warn of each step the view keys actions by that no interaction of the UX map carries out"):
            expect(self.rendered.warnings).to(contain(
                "PanelView.dc.html keys STEP_ACTIONS place-order/old-story/gone/step-2, which the UX map no longer links"))

    with context("when the canvas covers one scope"):
        with it("should say to publish it titled with the scope's name in front, ordering-ux-mockup.version-1"):
            canvas = ProjectStoryCanvas(project_root=self.root, ux_root=self.root / "ux", stories_root=self.root / "tests" / ".context",
                                        graph=self.graph, fixtures=RecordedFixtures(), scope="ordering", walk_type=QuietWalk)
            expect(canvas.render({"order-plan": order_screen()}).summary()).to(contain("titled exactly 'ordering-ux-mockup.version-1'"))

    # With no saved graph, Stories and UX are read first and the classes with the rest of the graph after them.
    with context("when the classes its steps name are still being read with the rest of the graph"):
        with before.each:
            canvas = ProjectStoryCanvas(project_root=self.root, ux_root=self.root / "ux", stories_root=self.root / "tests" / ".context",
                                        graph=self.graph, fixtures=RecordedFixtures(), walk_type=QuietWalk, classes_read=False)
            self.rendered = canvas.render({"order-plan": order_screen()})

        with it("should say in its summary that it is rendered again with the classes once they are read"):
            expect(self.rendered.summary()).to(contain(CLASSES_STILL_READ))

        with it("should say in its story explorer that the classes are still being read"):
            explorer = (self.rendered.version.folder / "project" / "screens" / "explorer.dc.html").read_text(encoding="utf-8")
            expect(explorer).to(contain(EXPLORER_CLASSES_STILL_READ))

    with context("when the classes its steps name are read"):
        with it("should say nothing of classes being read in its story explorer"):
            rendered = project_canvas(self.root, self.graph, RecordedFixtures()).render({"order-plan": order_screen()})
            explorer = (rendered.version.folder / "project" / "screens" / "explorer.dc.html").read_text(encoding="utf-8")
            expect(explorer).not_to(contain(EXPLORER_CLASSES_STILL_READ))

    with context("when a screen warns while the walk renders it, as for a story the fixtures bundle could not load"):
        with it("should name the warning in the summary, so the person sees why the screen draws no data"):
            canvas = ProjectStoryCanvas(project_root=self.root, ux_root=self.root / "ux", stories_root=self.root / "tests" / ".context",
                                        graph=self.graph, fixtures=RecordedFixtures(), walk_type=StoryNotLoadedWalk)
            expect(canvas.render({"order-plan": order_screen()}).summary()).to(contain('  - Canvas fixtures: story "Order Plan" not loaded'))

    with context("when the walk names a value a Windows console cannot print"):
        with before.each:
            canvas = ProjectStoryCanvas(project_root=self.root, ux_root=self.root / "ux", stories_root=self.root / "tests" / ".context",
                                        graph=self.graph, fixtures=RecordedFixtures(), walk_type=MinusSignWalk)
            self.rendered = canvas.render({"order-plan": order_screen()})
            self.bytes = io.BytesIO()
            self.console = io.TextIOWrapper(self.bytes, encoding="cp1252")

        with it("should print the summary to that console, writing the value as an escape"):
            self.rendered.print_summary(self.console)
            self.console.flush()
            expect(self.bytes.getvalue()).to(contain(b"Then the cart reads \\u2212$5.00"))

        with it("should keep the value as it is in the summary's text"):
            expect(self.rendered.summary()).to(contain("\u2212$5.00"))

        with it("should refuse to publish the version with a clean walk handed, since its own walk found the value left out"):
            expect(lambda: self.rendered.version.publish_at("https://claude.ai/artifact/one", NoMisses())).to(
                raise_error(UnshownStepValues, contain("\u2212$5.00")))

    with context("when the UX map names a screenshot for a screen"):
        with before.each:
            shot = {**UX_MAP, "screens": [{**UX_MAP["screens"][0], "image": "shots/order-plan.png"}]}
            write(self.root, "ux/ux.json", json.dumps(shot, indent=2))

        with context("kept beside ux.json under that path"):
            with before.each:
                (self.root / "ux" / "shots").mkdir(parents=True, exist_ok=True)
                (self.root / "ux" / "shots" / "order-plan.png").write_bytes(b"\x89PNG" + b"\x00" * 20000)
                self.rendered = project_canvas(self.root, self.graph, RecordedFixtures()).render({"order-plan": order_screen()})
                self.project = self.rendered.version.folder / "project"

            with it("should copy it into the version, which carries its own files"):
                expect((self.project / "shots" / "order-plan.png").read_bytes()).to(equal((self.root / "ux" / "shots" / "order-plan.png").read_bytes()))

            with it("should draw the story's thumbnail from the copy"):
                expect((self.project / "Main.dc.html").read_text(encoding="utf-8")).to(contain('src="shots/order-plan.png"'))

            with it("should name no screen as missing its screenshot"):
                expect(self.rendered.summary()).not_to(contain("no screenshot"))

        with context("that is nowhere in the UX root"):
            with before.each:
                self.rendered = project_canvas(self.root, self.graph, RecordedFixtures()).render({"order-plan": order_screen()})
                self.project = self.rendered.version.folder / "project"

            with it("should draw the story's thumbnail as No screenshot, not as an image the version does not hold"):
                story_map = (self.project / "Main.dc.html").read_text(encoding="utf-8")
                expect((story_map.count('src="shots/order-plan.png"'), "No screenshot" in story_map)).to(equal((0, True)))

            with it("should leave the screenshot out of the explorer's step groups"):
                expect((self.project / "screens" / "explorer.dc.html").read_text(encoding="utf-8")).not_to(contain("../shots/order-plan.png"))

            with it("should name the screen in the summary with where its screenshot is expected"):
                expected = (self.root / "ux" / "shots" / "order-plan.png").as_posix()
                expect(self.rendered.summary()).to(contain(f"  - order-plan: shots/order-plan.png, expected at {expected}"))

    with context("with a UX map whose scope links one of the story map's two epics"):
        with before.all:
            self.scoped_root = Path(SPEC_FOLDERS.made(prefix="scoped-canvas-")).resolve()
            write(self.scoped_root, "tests/.context/story-map.md", STORY_MAP + RETURN_EPIC)
            write(self.scoped_root, _SCENARIOS_FILE, SCENARIOS)
            write(self.scoped_root, "tests/story_tests/return-order/return-item/return_item_story.test.md", RETURN_SCENARIOS)
            write(self.scoped_root, "ux/ux.json", json.dumps({**UX_MAP, "scope": "[Place Order](#place-order)"}, indent=2))
            self.scoped_fixtures = RecordedFixtures()
            self.scoped = project_canvas(self.scoped_root, graph_of(self.scoped_root), self.scoped_fixtures).render({"order-plan": order_screen()})

        with after.all:
            shutil.rmtree(self.scoped_root, ignore_errors=True)

        with it("should build the fixtures bundle for the stories of that epic only"):
            expect(self.scoped_fixtures.stories).to(equal(["place-order/order-plan"]))

        with it("should draw only that epic's stories on the story map"):
            story_map = (self.scoped.version.folder / "project" / "Main.dc.html").read_text(encoding="utf-8")
            expect(("Order Plan" in story_map, "Return Item" in story_map)).to(equal((True, False)))

        with it("should carry in the canvas's graph only that epic and what is under it"):
            script = (self.scoped.version.folder / "project" / "graph.js").read_text(encoding="utf-8")
            carried = json.loads(script[len("window.CanvasGraph = "):].rstrip().rstrip(";"))
            paths = {node["facts"]["path"].split("/", 1)[0] for node in carried["practices"]["stories"]["nodes"]}
            expect(paths).to(equal({"place-order"}))

    with context("with a UX map whose scope links an increment of the thin slice"):
        with before.all:
            self.increment_root = Path(SPEC_FOLDERS.made(prefix="increment-canvas-")).resolve()
            write(self.increment_root, "tests/.context/story-map.md", STORY_MAP + RETURN_EPIC)
            write(self.increment_root, "tests/.context/thin-slice.md", THIN_SLICE)
            write(self.increment_root, _SCENARIOS_FILE, SCENARIOS)
            write(self.increment_root, "tests/story_tests/return-order/return-item/return_item_story.test.md", RETURN_SCENARIOS)
            write(self.increment_root, "ux/ux.json", json.dumps({**UX_MAP, "scope": "[First Returns](#increments/first-returns)"}, indent=2))
            self.increment_fixtures = RecordedFixtures()
            project_canvas(self.increment_root, graph_of(self.increment_root), self.increment_fixtures).render({"order-plan": order_screen()})

        with after.all:
            shutil.rmtree(self.increment_root, ignore_errors=True)

        with it("should build the fixtures bundle for the increment's stories only"):
            expect(self.increment_fixtures.stories).to(equal(["return-order/return-item"]))

    with context("with a UX map whose scope links no epic and no increment"):
        with it("should stop before starting a version, saying to link the increment or epics the canvas draws"):
            write(self.root, "ux/ux.json", json.dumps({**UX_MAP, "scope": "Place Order"}, indent=2))
            canvas = project_canvas(self.root, graph_of(self.root), RecordedFixtures())
            expect(lambda: canvas.render({"order-plan": order_screen()})).to(raise_error(UxMapScopesNothing))

    with context("with a UX map whose scope links a path that names no epic and no increment"):
        with it("should stop naming the path, saying to link the increment or epics by their paths"):
            write(self.root, "ux/ux.json", json.dumps({**UX_MAP, "scope": "[Pay Order](#pay-order)"}, indent=2))
            canvas = project_canvas(self.root, graph_of(self.root), RecordedFixtures())
            expect(lambda: canvas.render({"order-plan": order_screen()})).to(raise_error(ScopeLinkReachesNothing, contain("#pay-order")))

    with context("with a knowledge graph that reads no Stories practice"):
        with it("should stop saying the graph holds no story map to draw"):
            expect(lambda: StoryCanvasGraph(Graph())).to(raise_error(StoryMapNotOnGraph, contain("no Stories practice")))

    with context("when the project keeps one canvas and it is already published"):
        with before.each:
            write(self.root, "ux/design-canvas/versions.json", json.dumps({"keep_one": True, "version-1": "https://claude.ai/artifact/one"}))
            (self.root / "ux" / "design-canvas" / "version-1" / "project").mkdir(parents=True)
            self.rendered = project_canvas(self.root, self.graph, RecordedFixtures()).render({"order-plan": order_screen()})

        with it("should render into the published version"):
            expect(self.rendered.version.folder).to(equal(self.root / "ux" / "design-canvas" / "version-1"))

        with it("should say to publish it again at the link it already has"):
            expect(self.rendered.summary()).to(contain("https://claude.ai/artifact/one"))

        with it("should say to read the live canvas.json for people's edits first"):
            expect(self.rendered.summary()).to(contain("first read that canvas's live canvas.json for edits people made there"))

        with context("rendered again after that publish, with one screen changed"):
            with before.each:
                self.rendered.version.publish_at("https://claude.ai/artifact/one", NoMisses())
                changed = StoryScreen(title="Order Plan", story="Order Plan", markup=WrittenMarkup(head="", body="<main>{{ order.total }}</main>"),
                                      positions={"sc-ordace": [{"page": "plans"}, {"page": "order"}]})
                self.again = project_canvas(self.root, self.graph, RecordedFixtures()).render({"order-plan": changed})

            with it("should name exactly the files that differ from the publish, to publish those"):
                expect(self.again.changed).to(equal(["screens/order-plan.dc.html"]))
                expect(self.again.summary()).to(contain("The 1 file(s) that changed since the last publish"))
                expect(self.again.summary()).to(contain("are ready to publish"))

            with it("should say not to publish those files until the person says so in chat"):
                expect(self.again.summary()).to(contain("Do not publish them until the person says so in chat"))
                expect(self.again.summary()).to(contain("  - project/screens/order-plan.dc.html"))

        # Card 1c5dc90f214d: a screen taken off ux.json kept its page on the published canvas, and Mockup deleted
        # guidance-page-following and guidance-page-story-explorer by hand.
        with context("rendered again with the pages of a screen taken off the map still in the version"):
            with before.each:
                self.project = self.rendered.version.folder / "project"
                write(self.project, "screens/check-out.dc.html", "<x-dc>a screen taken off the map</x-dc>")
                write(self.project, "context/check-out.dc.html", "<x-dc>its context page</x-dc>")
                self.again = project_canvas(self.root, self.graph, RecordedFixtures()).render({"order-plan": order_screen()})

            with it("should take out the screen's page"):
                expect((self.project / "screens" / "check-out.dc.html").exists()).to(be_false)

            with it("should take out its context page"):
                expect((self.project / "context" / "check-out.dc.html").exists()).to(be_false)

            with it("should keep the page of each screen on the map, and the story explorer"):
                expect(sorted(path.name for path in (self.project / "screens").glob("*.dc.html"))).to(equal(["explorer.dc.html", "order-plan.dc.html"]))

            with it("should name the pages it took out"):
                expect(self.again.summary()).to(contain("context/check-out.dc.html"))
                expect(self.again.summary()).to(contain("screens/check-out.dc.html"))

            # Card 021408d03586: version-6 took out 37 pages of merged screens, and its canvas.json still placed a board
            # and a canvas page for each of them.
            with it("should place no board for a page it took out"):
                boards = json.loads((self.project / "canvas.json").read_text(encoding="utf-8"))["boards"]
                expect([name for name in boards if "check-out" in name]).to(equal([]))

        with context("rendered again as a new version, beside the live one"):
            with before.each:
                self.rendered.version.publish_at("https://claude.ai/artifact/one", NoMisses())
                self.beside = dataclasses.replace(project_canvas(self.root, self.graph, RecordedFixtures()), new_version=True).render({"order-plan": order_screen()})

            with it("should render into the next version"):
                expect(self.beside.version.folder).to(equal(self.root / "ux" / "design-canvas" / "version-2"))

            with it("should keep the live version and its link as they were"):
                expect(json.loads((self.root / "ux" / "design-canvas" / "versions.json").read_text(encoding="utf-8"))["version-1"]["link"]).to(equal("https://claude.ai/artifact/one"))

            with it("should say to publish it as a new canvas, not at the live one's link"):
                expect(self.beside.summary()).not_to(contain("https://claude.ai/artifact/one"))

    with context("whose scenarios file was written again, its story's heading moved down, after the graph read it"):
        with before.each:
            write(self.root, "tests/story_tests/place-order/order-plan/order_plan_story.test.md", "\n\n" + SCENARIOS)

        with after.each:
            write(self.root, "tests/story_tests/place-order/order-plan/order_plan_story.test.md", SCENARIOS)

        with it("should place the story at the line its graph node gives it, never reading the file for the story's name"):
            sources = project_canvas(self.root, self.graph, RecordedFixtures()).drawn(JsonUxMap().parse(UX_MAP)).sources
            scenario_file = (self.root / "tests/story_tests/place-order/order-plan/order_plan_story.test.md").as_posix()
            expect(sources["Order Plan"]).to(equal(f"{scenario_file}:1"))

    with context("when the fixtures cannot be built"):
        with before.each:
            self.canvas = project_canvas(self.root, self.graph, RefusedFixtures())

        with it("should stop with FixturesNotBuilt, saying what failed"):
            expect(lambda: self.canvas.render({"order-plan": order_screen()})).to(
                raise_error(FixturesNotBuilt, contain("story-test.ts: no export storyBindings")))

        with it("should render no canvas and write no screen"):
            try:
                self.canvas.render({"order-plan": order_screen()})
            except FixturesNotBuilt:
                pass
            project = self.root / "ux" / "design-canvas" / "version-1" / "project"
            expect((project / "canvas.json").exists()).to(be_false)
            expect((project / "screens" / "order-plan.dc.html").exists()).to(be_false)

        with it("should start no new version after a published one, leaving the canvas folder as it was"):
            published = project_canvas(self.root, self.graph, RecordedFixtures()).render({"order-plan": order_screen()}).version
            published.publish_at("https://claude.ai/artifact/one", NoMisses())
            try:
                self.canvas.render({"order-plan": order_screen()})
            except FixturesNotBuilt:
                pass
            expect((self.root / "ux" / "design-canvas" / "version-2").exists()).to(be_false)

    with context("when a screen is for a slug the UX map does not hold"):
        with it("should stop with ScreenNotOnUxMap, naming the slug"):
            expect(lambda: project_canvas(self.root, self.graph, RecordedFixtures()).render({"check-out": order_screen()})).to(
                raise_error(ScreenNotOnUxMap, contain("check-out")))

    with context("when the UX practice's root holds no ux.json"):
        with it("should stop with UxMapNotFound, naming the file and what to do"):
            (self.root / "ux" / "ux.json").unlink()
            expect(lambda: project_canvas(self.root, self.graph, RecordedFixtures()).render()).to(
                raise_error(UxMapNotFound, contain(str(self.root / "ux" / "ux.json"))))
            expect(lambda: project_canvas(self.root, self.graph, RecordedFixtures()).render()).not_to(raise_error(UxMapNotFound, contain("holding {}")))

    with context("when the project's ux.json is empty"):
        with it("should stop with UxMapUnreadable, naming the file"):
            write(self.root, "ux/ux.json", "")
            expect(lambda: project_canvas(self.root, self.graph, RecordedFixtures()).render()).to(
                raise_error(UxMapUnreadable, contain(str(self.root / "ux" / "ux.json"))))

    with context("when the UX map holds no screens"):
        with it("should stop with UxMapDrawsNoScreen before starting a version, naming the file and the missing screens"):
            write(self.root, "ux/ux.json", json.dumps({"scope": "[Place Order](#place-order)"}))
            expect(lambda: project_canvas(self.root, self.graph, RecordedFixtures()).render()).to(
                raise_error(UxMapDrawsNoScreen, contain(str(self.root / "ux" / "ux.json"), "holds no screen")))
            expect((self.root / "ux" / "design-canvas").exists()).to(be_false)

    with context("when the UX map's screens name nothing to draw them with, as a map an old project script drew from"):
        with it("should stop with UxMapDrawsNoScreen, naming the prototype_screen and production_views it lacks"):
            expect(lambda: project_canvas(self.root, self.graph, RecordedFixtures()).render()).to(
                raise_error(UxMapDrawsNoScreen, contain("prototype_screen", "production_views", "mockup.json")))

    with context("when the project's root is a relative path"):
        with it("should stop with ProjectRootNotAbsolute before building anything, naming the root"):
            expect(lambda: ProjectStoryCanvas(project_root=Path("work/lern"), ux_root=Path("work/lern/ux"), stories_root=Path("work/lern/tests"),
                                              graph=self.graph, fixtures=RecordedFixtures(), walk_type=QuietWalk)).to(
                raise_error(ProjectRootNotAbsolute, contain("work")))


PLACED_SCENARIOS = """# Story: Order Plan

#### Scenario: Customer orders two plans

*Given* the **Customer** has an empty cart
*When* the **Customer** orders the "Ace" plan
*Then* the order holds the "Ace" plan
*When* the **Customer** orders the "Atlas" plan
*Then* the order holds the "Ace" and "Atlas" plans

#### Scenario: Customer orders a plan

*Given* the **Customer** has an empty cart
*When* the **Customer** orders {example}
*Then* the cart shows {outcome}

#### Examples

| example | outcome |
| --- | --- |
| the Ace plan | the Ace plan |
| a plan no longer sold | the refusal |

#### Scenario: Customer browses the plans

*Given* the **Customer** has an empty cart
*When* the **Customer** opens the plans
*Then* the plans are listed
"""

_TWO_PLANS = "Order Plan › Customer orders two plans › "
_A_PLAN = "Order Plan › Customer orders a plan › "


def _step_link(key: str, place: int) -> str:
    """A screen's link to the step of key, a markdown link to the path of the scenario it is written under and the
    step's place there."""
    scenario = key.split(" › ")[1]
    return f"[{key}](#place-order/order-plan/{Name(scenario).kebab}/step-{place})"


# An outline row's own state is kept by the row's node id, never by its name.
_UNSOLD_ROW = "stories:Example:story_tests/place-order/order-plan/order_plan_story.test.md:a plan no longer sold"
# The screen opens on the plans; the first order's pair runs on the plans page with Ace's sheet open, and the second's
# opens the order with its cart; the outline's pair opens the order, and its unsold row stays on the plans with an error.
# The scenario no interaction carries out keeps no positions.
PLACED_UX_MAP = {"name": "Shop screens", "scope": "[Place Order](#place-order)", "screens": [
    {"name": "order-plan", "slug": "order-plan", "story_keys": [ORDER_PLAN], "state": {"page": "plans"},
     "interactions": [
         {"name": "order Ace", "pair": {"when": _step_link(_TWO_PLANS + 'the **Customer** orders the "Ace" plan', 2),
                                        "thens": [_step_link(_TWO_PLANS + 'the order holds the "Ace" plan', 3)]},
          "state": {"page": "plans", "sheet": "ace"}},
         {"name": "order Atlas", "pair": {"when": _step_link(_TWO_PLANS + 'the **Customer** orders the "Atlas" plan', 4),
                                          "thens": [_step_link(_TWO_PLANS + 'the order holds the "Ace" and "Atlas" plans', 5)]},
          "state": {"page": "order", "cartOpen": True}},
         {"name": "order a plan", "pair": {"when": _step_link(_A_PLAN + "the **Customer** orders {example}", 2),
                                           "thens": [_step_link(_A_PLAN + "the cart shows {outcome}", 3)]},
          "state": {"page": "order"}, "examples": {_UNSOLD_ROW: {"page": "plans", "error": "unsold"}}}]},
    {"name": "browse-plans", "slug": "browse-plans", "story_keys": []}]}


with description("a project's story screens, placed from the UX map on the knowledge graph") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="story-screens-")).resolve()
        write(self.root, "tests/.context/story-map.md", STORY_MAP)
        write(self.root, "tests/story_tests/place-order/order-plan/order_plan_story.test.md", PLACED_SCENARIOS)
        write(self.root, "ux/ux.json", json.dumps(PLACED_UX_MAP, indent=2))
        self.screens = project_canvas(self.root, graph_of(self.root), RecordedFixtures()).story_screens(order_screen())

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should make a screen for each screen of the UX map that keeps a state, and none for one that keeps none"):
        expect(list(self.screens)).to(equal(["order-plan"]))

    # Card a4bbd6153448: a project script asking for a screen left out met a bare KeyError, with no word of why.
    with it("should name each screen it leaves out with the reason"):
        expect(self.screens.left_out["browse-plans"]).to(contain("keeps no state of its own", "no interaction on it pairs a step of a scenario the canvas draws"))

    with it("should stop with ScreenLeftOut when a screen it leaves out is asked for, naming the screen and why"):
        expect(lambda: self.screens["browse-plans"]).to(raise_error(ScreenLeftOut, contain("browse-plans", "keeps no state of its own")))

    with it("should stop with ScreenNotOnUxMap when a screen the UX map does not hold is asked for"):
        expect(lambda: self.screens["check-out"]).to(raise_error(ScreenNotOnUxMap, contain("check-out")))

    with it("should open the screen at its own state for its story"):
        expect(self.screens["order-plan"].story_position).to(equal({"page": "plans"}))

    with it("should place the Givens at the screen's own state and each step group after them, one When→Then pair, at the state its interaction keeps"):
        expect(self.screens["order-plan"].positions["place-order/order-plan/customer-orders-two-plans"]).to(equal([
            {"page": "plans"}, {"page": "plans", "sheet": "ace"}, {"page": "order", "cartOpen": True}]))

    with it("should place an outline at the state its interaction keeps under its path, and a row that keeps its own under the outline's path and the row's place"):
        positions = self.screens["order-plan"].positions
        expect((positions["place-order/order-plan/customer-orders-a-plan"], positions["place-order/order-plan/customer-orders-a-plan/1"])).to(equal((
            [{"page": "plans"}, {"page": "order"}], [{"page": "plans"}, {"page": "plans", "error": "unsold"}])))

    with it("should give a row that keeps no state of its own no positions of its own"):
        expect(self.screens["order-plan"].positions).not_to(have_key("place-order/order-plan/customer-orders-a-plan/0"))

    with it("should show the first story the screen shows, at its own artboard"):
        screen = self.screens["order-plan"]
        expect((screen.title, screen.story, screen.artboard)).to(equal(("Order Plan", "Order Plan", "/screens/order-plan.dc.html")))

    with it("should keep each step group's own state, in order, none for the Givens, for the states the screen hands its markup"):
        expect(self.screens["order-plan"].step_group_states["place-order/order-plan/customer-orders-two-plans"]).to(equal([
            None, {"page": "plans", "sheet": "ace"}, {"page": "order", "cartOpen": True}]))

    with it("should keep an outline row's own states under the outline's path and the row's place, as its positions are kept"):
        states = self.screens["order-plan"].step_group_states
        expect((states["place-order/order-plan/customer-orders-a-plan/1"], "place-order/order-plan/customer-orders-a-plan/0" in states)).to(equal((
            [None, {"page": "plans", "error": "unsold"}], False)))


# The first order's pair keeps no state, so its step group, like the scenario's Givens before it, keeps none of its own.
_STATELESS_FIRST_PAIR = {**PLACED_UX_MAP, "screens": [
    {**PLACED_UX_MAP["screens"][0], "interactions": [{k: v for k, v in PLACED_UX_MAP["screens"][0]["interactions"][0].items() if k != "state"},
                                                     *PLACED_UX_MAP["screens"][0]["interactions"][1:]]},
    PLACED_UX_MAP["screens"][1]]}


with description("a project's story screen whose first step group keeps no state of its own") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="story-screens-givens-")).resolve()
        write(self.root, "tests/.context/story-map.md", STORY_MAP)
        write(self.root, "tests/story_tests/place-order/order-plan/order_plan_story.test.md", PLACED_SCENARIOS)
        write(self.root, "ux/ux.json", json.dumps(_STATELESS_FIRST_PAIR, indent=2))
        self.screen = project_canvas(self.root, graph_of(self.root), RecordedFixtures()).story_screens(order_screen())["order-plan"]

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should place that group, as the Givens before it, at the screen's own state"):
        expect(self.screen.positions["place-order/order-plan/customer-orders-two-plans"][:2]).to(equal([{"page": "plans"}, {"page": "plans"}]))

    with it("should keep no state for that group or the Givens among the step group states, so they reach no state and the screen builds them"):
        expect(self.screen.step_group_states["place-order/order-plan/customer-orders-two-plans"]).to(equal([None, None, {"page": "order", "cartOpen": True}]))


with description("a project's story canvas whose ux.json is the UX map's slice of the knowledge graph") as self:
    with before.all:
        from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice

        self.root = Path(SPEC_FOLDERS.made(prefix="story-slice-")).resolve()
        write(self.root, "tests/.context/story-map.md", STORY_MAP)
        write(self.root, "tests/story_tests/place-order/order-plan/order_plan_story.test.md", PLACED_SCENARIOS)
        write(self.root, "ux/ux.json", json.dumps(PLACED_UX_MAP, indent=2))
        nested = graph_of(self.root)
        self.nested_screens = project_canvas(self.root, nested, RecordedFixtures()).story_screens(order_screen())
        write(self.root, "ux/ux.json", UxGraphSlice(nested).text_of("ux.json"))
        self.graph = graph_of(self.root)
        canvas = project_canvas(self.root, self.graph, RecordedFixtures())
        self.screens = canvas.story_screens(order_screen())
        rendered = canvas.render({"order-plan": self.screens["order-plan"]})
        script = (rendered.version.folder / "project" / "graph.js").read_text(encoding="utf-8")
        self.carried = json.loads(script[len("window.CanvasGraph = "):].rstrip().rstrip(";"))
        self.written = json.loads((self.root / "ux" / "ux.json").read_text(encoding="utf-8"))

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should place every screen as the nested map does"):
        expect({slug: (screen.positions, screen.story_position) for slug, screen in self.screens.items()}).to(
            equal({slug: (screen.positions, screen.story_position) for slug, screen in self.nested_screens.items()}))

    with it("should carry the graph in the canvas's own folder, holding the UX map and the story map"):
        expect(sorted(self.carried["practices"])).to(equal(["stories", "ux"]))

    with it("should carry each interaction's state on its node, and its pair as edges to the steps' nodes"):
        states = [node for node in self.carried["practices"]["ux"]["nodes"] if node["type"] == "Interaction" and "state" in node.get("facts", {})]
        whens = [edge for edge in self.carried["practices"]["ux"]["edges"] if edge["kind"] == "whenStep"]
        step_ids = {node["node_id"] for node in self.carried["practices"]["stories"]["nodes"]}
        expect((len(states), len(whens), all(edge["child"] in step_ids for edge in whens))).to(equal((3, 3, True)))

    with it("should write ux.json back as the slice, naming the screen's prototype"):
        screen = next(node for node in self.written["practices"]["ux"]["nodes"] if node["name"] == "order-plan")
        expect(screen["facts"]["prototype"]).to(equal("screens/order-plan.dc.html"))


_ORDERS_ACE = 'the **Customer** orders the "Ace" plan'
_PICKS_ACE = 'the **Customer** picks the "Ace" plan'


with description("a project's story canvas whose ux.json pairs steps reworded since it was written") as self:
    with before.all:
        from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice

        self.root = Path(SPEC_FOLDERS.made(prefix="story-reworded-")).resolve()
        scenarios = "tests/story_tests/place-order/order-plan/order_plan_story.test.md"
        write(self.root, "tests/.context/story-map.md", STORY_MAP)
        write(self.root, scenarios, PLACED_SCENARIOS)
        write(self.root, "ux/ux.json", json.dumps(PLACED_UX_MAP, indent=2))
        nested = graph_of(self.root)
        sliced = UxGraphSlice(nested).of_file("ux.json")
        edges = sliced["practices"]["ux"]["edges"]
        self.old = next(edge["child"] for edge in edges if edge["kind"] == "whenStep" and ":When:" in edge["child"] and "orders two plans" in edge["child"])
        write(self.root, "ux/ux.json", json.dumps(sliced, indent=2) + "\n")
        write(self.root, scenarios, PLACED_SCENARIOS.replace(_ORDERS_ACE, _PICKS_ACE, 1))
        graph = graph_of(self.root)
        self.new = next(node.node_id for node in graph.practices.named("stories").reading.in_graph.nodes() if node.name == "when " + _PICKS_ACE)
        canvas = project_canvas(self.root, graph, RecordedFixtures())
        self.rendered = canvas.render({"order-plan": canvas.story_screens(order_screen())["order-plan"]})
        self.written = json.loads((self.root / "ux" / "ux.json").read_text(encoding="utf-8"))

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should write ux.json back with the reworded step's link under its new id, matched by its path"):
        children = [edge["child"] for edge in self.written["practices"]["ux"]["edges"] if edge["kind"] == "whenStep"]
        expect((self.new in children, self.old in children)).to(equal((True, False)))

    with it("should carry in its result the warning that it re-linked the step, from its old id to its new one"):
        expect(" ".join(self.rendered.warnings)).to(contain(f"from {self.old}", f"to {self.new}"))

    with it("should say each warning in its summary"):
        expect(self.rendered.summary()).to(contain(*(f"  - {warning}" for warning in self.rendered.warnings)))


# Card a4bbd6153448: a slice CDD wrote before 2026-12-07 names each step by its marked id and its marked path, which no
# step the graph reads now has, so every link of the screen's interactions is stale; a screen that keeps no state of its
# own then has nothing to draw, and is left out with the stale links named.
_MARK = " <!-- id:sc-d45vjf -->"


def _marked_link(edge: dict) -> dict:
    """edge as CDD wrote it before 2026-12-07: its step's id and path with the scenario's mark in them."""
    file, rest = edge["child"].rsplit(".md:", 1)
    scenario, checksum = rest.rsplit(":", 1)
    paths = [path.replace("/customer-orders-two-plans/", "/customer-orders-two-plans-id-sc-d45vjf/") for path in edge["facts"]["step_path"]]
    return {**edge, "child": f"{file}.md:{scenario}{_MARK}:{checksum}", "facts": {**edge["facts"], "step_path": paths}}


with description("a project's story screen whose ux.json links its steps by ids and paths the graph no longer holds") as self:
    with before.all:
        from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice

        self.root = Path(SPEC_FOLDERS.made(prefix="story-stale-links-")).resolve()
        write(self.root, "tests/.context/story-map.md", STORY_MAP)
        write(self.root, "tests/story_tests/place-order/order-plan/order_plan_story.test.md", PLACED_SCENARIOS)
        stateless = {**PLACED_UX_MAP, "screens": [{**PLACED_UX_MAP["screens"][0], "state": {},
                                                   "interactions": PLACED_UX_MAP["screens"][0]["interactions"][:2]}]}
        write(self.root, "ux/ux.json", json.dumps(stateless, indent=2))
        sliced = UxGraphSlice(graph_of(self.root)).of_file("ux.json")
        edges = sliced["practices"]["ux"]["edges"]
        sliced["practices"]["ux"]["edges"] = [_marked_link(edge) if edge["kind"] in ("whenStep", "thenSteps") else edge for edge in edges]
        self.stale = sum(1 for edge in edges if edge["kind"] in ("whenStep", "thenSteps"))
        write(self.root, "ux/ux.json", json.dumps(sliced, indent=2) + "\n")
        self.screens = project_canvas(self.root, graph_of(self.root), RecordedFixtures()).story_screens(order_screen())

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should leave the screen out"):
        expect(list(self.screens)).to(equal([]))

    with it("should give as the reason how many links of its interactions are stale, and what to do"):
        expect(self.screens.left_out["order-plan"]).to(contain(f"{self.stale} links of its interactions to steps are stale", "drop_identity_marks.py"))


# A scenario only a story test in Python writes: its steps have paths, the story's path, the scenario's kebab name and
# each step's place, so the links of the pair an interaction carries out are written by those paths.
_CODE_ONLY_STORY_TEST = '''from story_test import given, scenario, story, then, when

with story("Order Plan"):
    with scenario("Customer orders by voice"):
        with given("an empty cart"):
            cart = Cart()
        with when("the Customer says Ace"):
            cart.order("Ace")
        with then("the cart holds Ace"):
            assert cart.plans == ["Ace"]
'''


with description("a project's story canvas whose ux.json pairs steps only a story test in code writes") as self:
    with before.all:
        from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice

        self.root = Path(SPEC_FOLDERS.made(prefix="story-unwritten-")).resolve()
        write(self.root, "tests/.context/story-map.md", STORY_MAP)
        write(self.root, "tests/story_tests/place-order/order-plan/order_plan_story.test.md", PLACED_SCENARIOS)
        write(self.root, "tests/story_tests/place-order/order-plan/order_plan_story.test.py", _CODE_ONLY_STORY_TEST)
        voice = "Order Plan › Customer orders by voice › "
        spoken = {"name": "say Ace", "pair": {"when": f"[{voice}the Customer says Ace](#place-order/order-plan/customer-orders-by-voice/step-2)",
                                              "thens": [f"[{voice}the cart holds Ace](#place-order/order-plan/customer-orders-by-voice/step-3)"]}}
        screen = {**PLACED_UX_MAP["screens"][0], "interactions": [*PLACED_UX_MAP["screens"][0]["interactions"], spoken]}
        write(self.root, "ux/ux.json", json.dumps({**PLACED_UX_MAP, "screens": [screen, *PLACED_UX_MAP["screens"][1:]]}, indent=2))
        write(self.root, "ux/ux.json", UxGraphSlice(graph_of(self.root)).text_of("ux.json"))
        canvas = project_canvas(self.root, graph_of(self.root), RecordedFixtures())
        self.rendered = canvas.render({"order-plan": canvas.story_screens(order_screen())["order-plan"]})

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should keep the link to the When in ux.json, written by the step's path"):
        expect((self.root / "ux" / "ux.json").read_text(encoding="utf-8")).to(contain("place-order/order-plan/customer-orders-by-voice/step-2"))

    with it("should render the canvas leaving no link out"):
        expect(self.rendered.warnings).to(equal([]))


PROTOTYPE = '<div class="flow">{{ order.plan }}</div>\n<script src="multiline.js"></script>\n'
# The map names what every screen is drawn with, so the canvas renders through the UX practice's operation with no
# project script: the theme, the prototype screen ported from another canvas, and the production views a screen mounts.
CONFIGURED_UX_MAP = {"name": "Shop screens", "scope": "[Place Order](#place-order)", "theme": "dark",
                     "prototype_screen": {"component": "flow", "file": "proto/Main.dc.html", "needs": {"multiline.js": "proto/multiline.js"},
                                          "head": '<script src="../multiline.js"></script>', "inputs": ["order"],
                                          "root_class": "shop-screen", "size": "100%,844px"},
                     "production_views": {"entry": "src/canvas-views.tsx", "folder": "shop", "namespace": "Shop"},
                     "screens": [{**PLACED_UX_MAP["screens"][0]},
                                 {"name": "check-out", "slug": "check-out", "story_keys": [ORDER_PLAN], "state": {"page": "pay"},
                                  "view": "CheckOutScreen"}]}


def configured_root(prefix: str, ux_map: dict) -> Path:
    root = Path(SPEC_FOLDERS.made(prefix=prefix)).resolve()
    write(root, "tests/.context/story-map.md", STORY_MAP)
    write(root, "tests/story_tests/place-order/order-plan/order_plan_story.test.md", PLACED_SCENARIOS)
    write(root, "proto/Main.dc.html", PROTOTYPE)
    write(root, "proto/multiline.js", "window.multiline = true;\n")
    write(root, "ux/ux.json", json.dumps(ux_map, indent=2))
    return root


with description("a project's story canvas configured on its UX map") as self:
    with before.all:
        from cdd_guidance.practices.ux.model.claude_design.mounted_view import MountedViewMarkup

        self.mounted_type = MountedViewMarkup
        self.root = configured_root("cdd-story-configured-", CONFIGURED_UX_MAP)
        self.canvas = project_canvas(self.root, graph_of(self.root), RecordedFixtures())
        self.screens = self.canvas.configured_screens()

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should draw each screen that keeps a state from the prototype screen the map names, taking the bound objects it lists"):
        markup = self.screens["order-plan"].markup
        expect((type(markup), markup.component, markup.inputs, self.screens["order-plan"].root_class)).to(
            equal((PortedCanvasMarkup, "flow", ("order",), "shop-screen")))

    with it("should copy the prototype's component and the files it needs from the project, as the map names them"):
        expect(self.screens["order-plan"].markup.sources()).to(equal({
            "screens/flow.dc.html": self.root / "proto" / "Main.dc.html", "multiline.js": self.root / "proto" / "multiline.js"}))

    with it("should place each screen at the states its steps keep, as the story screens are placed"):
        expect(self.screens["order-plan"].story_position).to(equal({"page": "plans"}))

    with it("should mount the production view a screen names, from the views the map names"):
        markup = self.screens["check-out"].markup
        expect((type(markup), markup.view, markup.bundle.entry, markup.bundle.namespace, markup.bundle.project_root)).to(
            equal((self.mounted_type, "CheckOutScreen", "src/canvas-views.tsx", "Shop", self.root)))

    with it("should draw every screen in the theme the map names"):
        expect({screen.theme for screen in self.screens.values()}).to(equal({"dark"}))


with description("a project's story canvas rendered with no screens handed, from the screens its UX map names") as self:
    with before.all:
        self.root = configured_root("cdd-story-unhanded-", {**CONFIGURED_UX_MAP, "screens": CONFIGURED_UX_MAP["screens"][:1]})
        self.fixtures = RecordedFixtures()
        rendered = project_canvas(self.root, graph_of(self.root), self.fixtures).render()
        self.project = rendered.version.folder / "project"

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should write the prototype screen of each screen that keeps a state, in the map's theme"):
        screen = (self.project / "screens" / "order-plan.dc.html").read_text(encoding="utf-8")
        expect(('<dc-import name="flow"' in screen, 'data-theme="dark"' in screen)).to(equal((True, True)))

    with it("should copy the prototype's component beside the screens"):
        expect((self.project / "screens" / "flow.dc.html").is_file()).to(be_true)

    with it("should build the fixtures bundle for every story on the map, by its path, though placing the screens drew the map again"):
        expect(self.fixtures.stories).to(equal(["place-order/order-plan"]))

    with it("should keep the map's configuration when it names the screen's prototype on ux.json"):
        written = json.loads((self.root / "ux" / "ux.json").read_text(encoding="utf-8"))
        expect((written["theme"], written["prototype_screen"]["component"], written["screens"][0]["prototype"])).to(
            equal(("dark", "flow", "screens/order-plan.dc.html")))


with description("a project's story canvas configured on a UX map kept as the graph's slice") as self:
    with before.all:
        from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice

        self.root = configured_root("cdd-story-configured-slice-", CONFIGURED_UX_MAP)
        nested = graph_of(self.root)
        self.nested = project_canvas(self.root, nested, RecordedFixtures()).configured_screens()
        write(self.root, "ux/ux.json", UxGraphSlice(nested).text_of("ux.json"))
        self.screens = project_canvas(self.root, graph_of(self.root), RecordedFixtures()).configured_screens()

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should configure every screen as the nested map does"):
        expect({slug: (type(screen.markup), screen.theme, screen.positions) for slug, screen in self.screens.items()}).to(
            equal({slug: (type(screen.markup), screen.theme, screen.positions) for slug, screen in self.nested.items()}))


with description("a screen image on the UX map the knowledge graph reads") as self:
    with before.all:
        from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice

        imaged = {**PLACED_UX_MAP, "screens": [{**PLACED_UX_MAP["screens"][0], "image": "images/order-plan.png"}]}
        self.root = configured_root("cdd-story-image-", imaged)
        graph = graph_of(self.root)
        self.screen = next(node for node in graph.practices.named("ux").reading.in_graph.nodes("Screen") if node.name == "order-plan")
        write(self.root, "ux/ux.json", UxGraphSlice(graph).text_of("ux.json"))
        self.sliced = project_canvas(self.root, graph_of(self.root), RecordedFixtures()).ux_map()

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be a fact of the screen's node"):
        expect(self.screen.get_fact("image")).to(equal("images/order-plan.png"))

    with it("should be kept when the map is written as the graph's slice, so the canvas's thumbnails show it"):
        expect(self.sliced.find_screen("order-plan").image).to(equal("images/order-plan.png"))
